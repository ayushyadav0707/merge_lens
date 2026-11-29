import json
from dataclasses import asdict

import pytest

from mergelens.agents import advisory
from mergelens.rank import RankReport
from mergelens.runner import SandboxResult, SandboxStatus


pytestmark = pytest.mark.advisory
BASE = "a" * 40
HEAD = "b" * 40
IMAGE = "sha256:" + "c" * 64
TEST = "tests/test_example.py::test_one"


@pytest.fixture
def ranking(monkeypatch):
    report = RankReport(BASE, HEAD, "coverage-based", ((TEST, 2.0, ("Covered two changed lines",)),))
    monkeypatch.setattr(advisory, "rank_repository", lambda *args, **kwargs: report)
    return report


def test_offline_analyst_keeps_original_ranking_and_never_runs_tests(tmp_path, monkeypatch, ranking):
    def unexpected(*args, **kwargs):
        pytest.fail("Verifier was called without an explicit request")

    monkeypatch.setattr(advisory, "_verify_tests", unexpected)
    result = advisory.run_advisory(tmp_path, BASE, HEAD, stored_data=tmp_path)
    assert result.ranking is ranking
    assert result.verification is None
    assert result.advisory_only is True
    assert set(asdict(result)) == {"ranking", "note", "verification", "advisory_only"}


@pytest.mark.parametrize("proposed_note", ["edit_file", "approve_merge", {"command": ["sh"]}])
def test_model_cannot_request_edits_approval_or_commands(tmp_path, monkeypatch, ranking, proposed_note):
    original = tmp_path / "tracked.py"
    original.write_bytes(b"VALUE = 1\n")

    class Model:
        def choose_note(self, facts):
            assert facts == advisory.ReviewFacts(ranked_tests=1, has_changed_coverage=True)
            return proposed_note

    def unexpected(*args, **kwargs):
        pytest.fail("Invalid model output reached the verifier")

    monkeypatch.setattr(advisory, "_verify_tests", unexpected)
    request = advisory.VerificationRequest(tmp_path, IMAGE, (TEST,))
    with pytest.raises(ValueError, match="predefined note"):
        advisory.run_advisory(tmp_path, BASE, HEAD, stored_data=tmp_path, model=Model(), verification=request)
    assert original.read_bytes() == b"VALUE = 1\n"


def test_verifier_checks_head_and_uses_only_the_sandboxed_pytest_command(tmp_path, monkeypatch, ranking):
    source = tmp_path / "tracked.py"
    source.write_bytes(b"VALUE = 1\n")
    revision = object()
    commands = []

    def read_revision(repository, commit):
        assert (repository, commit) == (tmp_path, HEAD)
        return revision

    def check_snapshot(snapshot, files):
        assert (snapshot, files) == (tmp_path, revision)

    class Runner:
        def run(self, command, repository, output, **options):
            commands.append(command)
            assert repository == tmp_path
            assert not output.is_relative_to(repository)
            assert options["image"] == IMAGE
            assert options["artifacts"] == ["tests.json"]
            output.mkdir()
            phase_reports = [[phase, "passed", 0.01] for phase in ("setup", "call", "teardown")]
            (output / "tests.json").write_text(json.dumps({"collected": [TEST], "reports": {TEST: phase_reports}}))
            return SandboxResult(SandboxStatus.COMPLETED, 0, "", "")

    monkeypatch.setattr(advisory, "SandboxRunner", Runner)
    monkeypatch.setattr(advisory, "revision_files", read_revision)
    monkeypatch.setattr(advisory, "verify_snapshot", check_snapshot)
    request = advisory.VerificationRequest(tmp_path, IMAGE, (TEST,))
    result = advisory.run_advisory(tmp_path, BASE, HEAD, stored_data=tmp_path, verification=request)
    assert result.ranking is ranking
    assert result.verification == {TEST: "pass"}
    assert commands == [["pytest", "-p", "no:cacheprovider", "-p", "mergelens_pytest", "--rootdir=/repo", "-q", "--", TEST]]
    assert source.read_bytes() == b"VALUE = 1\n"


def test_verifier_rejects_a_test_outside_the_ranking(tmp_path, monkeypatch, ranking):
    def unexpected(*args, **kwargs):
        pytest.fail("Unranked test reached the sandbox")

    monkeypatch.setattr(advisory, "_verify_tests", unexpected)
    request = advisory.VerificationRequest(tmp_path, IMAGE, ("other.py::test_unknown",))
    with pytest.raises(ValueError, match="original ranking"):
        advisory.run_advisory(tmp_path, BASE, HEAD, stored_data=tmp_path, verification=request)
