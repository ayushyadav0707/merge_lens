import json
import subprocess
from pathlib import Path

import pytest

from mergelens.analysis import Change
from mergelens.bench.records import TestRecord as Record
from mergelens.bench.toy import create_case, toy_cases
from mergelens.cli import format_rank
from mergelens.features import RankingTest
from mergelens.features.stored import save_benchmark_inputs
from mergelens.rank import RankError, rank_all, rank_repository
from mergelens.rankers import CoverageRanker

SNAPSHOT = Path(__file__).parent / "fixtures" / "toy" / "rank.txt"
OTHER_EARLY_ID = "test_toy0.py::test_op0"
OTHER_LATE_ID = "test_toy0.py::test_op1"
RELEVANT = "test_toy3.py::test_op2"


@pytest.fixture
def saved_case(tmp_path):
    case = create_case(toy_cases()[0], tmp_path / "toy-case", "a" * 40, None, "c" * 64)
    root = case.directory
    records = [
        Record(case.spec.case_id, test_id, test_id.split("::")[0], duration, True, True, False)
        for test_id, duration in ((OTHER_LATE_ID, 0.1), (RELEVANT, 0.3), (OTHER_EARLY_ID, 2.0))
    ]
    coverage = root / "observations" / "coverage"
    coverage.mkdir(parents=True)
    (coverage / "coverage.json").write_text(
        json.dumps({"files": {"/repo/toy3.py": {"contexts": {"10": [RELEVANT + "|run"]}}}}),
        encoding="utf-8",
    )
    save_benchmark_inputs(root, case.identity.fixed_commit, records)
    return root


def from_saved(case):
    return rank_repository(case / "git", "HEAD", "HEAD^", ranker_name="coverage-based")


def test_toy_rank_matches_snapshot_and_is_byte_deterministic(saved_case):
    result = from_saved(saved_case)
    assert [entry[0] for entry in result.tests] == [RELEVANT, OTHER_EARLY_ID, OTHER_LATE_ID]
    assert all(reasons for _, _, reasons in result.tests)
    expected = SNAPSHOT.read_bytes()
    assert format_rank(result, "text").encode("utf-8") == expected
    assert format_rank(from_saved(saved_case), "text").encode("utf-8") == expected
    first_json = format_rank(result, "json")
    assert first_json == format_rank(from_saved(saved_case), "json")
    assert [test["test_id"] for test in json.loads(first_json)["tests"]] == [
        RELEVANT, OTHER_EARLY_ID, OTHER_LATE_ID,
    ]


def test_ranking_ignores_missing_and_unreadable_changed_outcomes(saved_case, monkeypatch):
    empty_outcomes = format_rank(from_saved(saved_case), "json")
    changed = saved_case / "observations" / "changed-tests"
    changed.mkdir()
    labels = saved_case / "labels.json"
    labels.write_text('{"different":true}', encoding="utf-8")
    (changed / "tests.json").write_text("no ranking data", encoding="utf-8")
    original_open = Path.open
    attempts = []

    def open_allowed(path, *args, **kwargs):
        if path == labels or path.is_relative_to(changed):
            attempts.append(path)
            raise PermissionError("changed outcomes are unreadable")
        return original_open(path, *args, **kwargs)

    original_run = subprocess.run

    def only_git(command, *args, **kwargs):
        assert command[0] == "git", "ranking invoked a non-Git subprocess"
        return original_run(command, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_allowed)
    monkeypatch.setattr(subprocess, "run", only_git)
    assert empty_outcomes == format_rank(from_saved(saved_case), "json")
    assert attempts == []


def test_rank_reports_missing_coverage(saved_case):
    (saved_case / "observations" / "coverage" / "coverage.json").unlink()
    with pytest.raises(RankError, match="coverage"):
        from_saved(saved_case)


def test_rank_reports_unknown_revision(saved_case):
    with pytest.raises(RankError, match="revision"):
        rank_repository(saved_case / "git", "HEAD", "unavailable-commit", ranker_name="coverage-based")


def test_rank_cli_refuses_to_exclude_a_changed_python_file(saved_case):
    pytest.importorskip("typer")
    from typer.testing import CliRunner

    from mergelens.cli import create_app

    result = CliRunner().invoke(create_app(), [
        "rank", "--repo", str(saved_case / "git"), "--base", "HEAD", "--head", "HEAD^",
        "--analysis-fixture", "toy3.py",
    ])
    assert result.exit_code == 2
    assert "tracked and unchanged" in result.output


def test_rank_rejects_truncated_stored_test_list(saved_case):
    (saved_case / "tests.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(RankError, match="test history hash mismatch"):
        from_saved(saved_case)


def test_rank_requires_coverage_from_base_revision(saved_case):
    with pytest.raises(RankError, match="coverage.*base"):
        rank_repository(saved_case / "git", "HEAD^", "HEAD", ranker_name="coverage-based")


def test_rank_requires_recorded_provenance_for_legacy_inputs(saved_case):
    (saved_case / "rank-inputs.json").unlink()
    with pytest.raises(RankError, match="provenance.*regenerate"):
        from_saved(saved_case)


def test_rank_uses_collection_revision_when_saved_head_moves(saved_case):
    original = from_saved(saved_case)
    git = saved_case / "git"
    (git / "HEAD").write_text(original.head_commit + "\n", encoding="ascii")

    with pytest.raises(RankError, match="coverage.*base"):
        rank_repository(git, "HEAD", original.base_commit, ranker_name="coverage-based")
    assert rank_repository(git, original.base_commit, original.head_commit) == original


class ScriptedRanker:
    name = "scripted"

    def __init__(self, rows):
        self.rows = rows

    def rank(self, change, tests):
        return self.rows


@pytest.fixture
def candidate():
    return RankingTest(Record("case", "test.py::test", "test.py", 1.0, True, True, False), {})


def test_rank_rejects_non_permutation(candidate):
    with pytest.raises(RankError, match="permutation"):
        rank_all(Change({}, {}, {}), (candidate,), ScriptedRanker([]))


@pytest.mark.parametrize("reasons", [(), ("",)])
def test_rank_rejects_missing_reasons(candidate, reasons):
    with pytest.raises(RankError, match="reason"):
        rank_all(Change({}, {}, {}), (candidate,), ScriptedRanker([(candidate.record.test_id, 0, reasons)]))


def test_rank_permutation_property():
    hypothesis = pytest.importorskip("hypothesis", exc_type=ImportError)
    from hypothesis import strategies as st

    @hypothesis.settings(derandomize=True, database=None)
    @hypothesis.given(st.lists(st.integers(min_value=0, max_value=30), min_size=1, max_size=15, unique=True))
    def check(values):
        tests = tuple(
            RankingTest(Record("case", f"test.py::test_{n}", "test.py", n, True, True, False), {})
            for n in values
        )
        ordered = rank_all(Change({}, {}, {}), tests, CoverageRanker())
        assert [entry[0] for entry in ordered] == sorted(test.record.test_id for test in tests)
        assert all(entry[2] for entry in ordered)

    check()


def test_typer_cli_toy_smoke_and_errors(saved_case):
    pytest.importorskip("typer")
    from typer.testing import CliRunner
    from mergelens.cli import create_app

    runner = CliRunner()
    args = ["rank", "--repo", str(saved_case / "git"), "--base", "HEAD", "--head", "HEAD^"]
    outcome = runner.invoke(create_app(), args)
    assert outcome.exit_code == 0, outcome.output
    assert outcome.stdout.encode("utf-8") == SNAPSHOT.read_bytes()
    outcome = runner.invoke(create_app(), [*args, "--format", "json"])
    assert outcome.exit_code == 0, outcome.output
    assert [row["test_id"] for row in json.loads(outcome.stdout)["tests"]] == [
        RELEVANT, OTHER_EARLY_ID, OTHER_LATE_ID,
    ]

    without_coverage = saved_case / "observations" / "coverage" / "coverage.json"
    without_coverage.unlink()
    outcome = runner.invoke(create_app(), args)
    assert outcome.exit_code == 2
    assert "coverage" in outcome.output
