import builtins
import csv
import hashlib
import io
import json
import os
import subprocess
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

from mergelens.bench.reproduce import git_environment, reproduce
from mergelens.bench.toy import create_case, run_case, toy_cases
from mergelens.report.toy import write_report
from mergelens.runner import SandboxResult, SandboxRunner, SandboxStatus


REVISION = "a" * 40
IMAGE_ID = "sha256:" + "b" * 64
LOCK_HASH = "c" * 64


def test_generator_has_twelve_cases_and_varies_known_failure_positions():
    cases = toy_cases()
    assert cases == toy_cases()
    assert cases != toy_cases(seed=3)
    assert len({case.case_id for case in cases}) == 12
    assert len({case.module for case in cases}) >= 3
    assert len({(case.module, case.function) for case in cases}) == 12
    assert {case.test_id for case in cases} == set(cases[0].preexisting_tests)
    assert {case.add_probe for case in cases} == {True, False}


def test_generator_records_exact_reproducible_git_commits(tmp_path):
    spec = toy_cases()[0]
    first = create_case(spec, tmp_path / "first", REVISION, IMAGE_ID, LOCK_HASH)
    second = create_case(spec, tmp_path / "second", REVISION, IMAGE_ID, LOCK_HASH)
    assert len(first.identity.fixed_commit) == len(first.identity.buggy_commit) == 40
    assert first.identity.fixed_commit != first.identity.buggy_commit
    assert first.identity.fixed_commit == second.identity.fixed_commit
    assert first.identity.buggy_commit == second.identity.buggy_commit
    assert first.patch.read_bytes() == second.patch.read_bytes()
    assert reproduce(first.fixed, first.patch, tmp_path / "reversed").applied


class ScriptedRunner:
    """Supply fixture observations to test orchestration without executing project code."""

    def __init__(self, case, *, positive=True):
        self.case = case
        self.positive = positive
        self.calls = []

    def run(self, command, repo, output, *, artifacts, **kwargs):
        self.calls.append(output.name)
        output.mkdir(parents=True)
        spec = self.case.spec
        fixed_nodes = list(spec.preexisting_tests) + ([spec.probe_id] if spec.add_probe else [])
        if command[0] == "coverage":
            files = {}
            for file_index in range(4):
                module = f"toy{file_index}"
                contexts = {
                    str(2 + 4 * slot): [f"test_{module}.py::test_op{slot}|run"]
                    for slot in range(3)
                }
                if spec.add_probe and module == spec.module:
                    line = str(2 + 4 * int(spec.function[-1]))
                    contexts[line].append(spec.probe_id + "|run")
                files[module + ".py"] = {"contexts": contexts}
            (output / "coverage.json").write_text(json.dumps({"files": files}))
            return SandboxResult(SandboxStatus.COMPLETED, 0, "", "")
        changed = repo.name == "label-input"
        failures = set()
        if changed:
            ranking = self.case.directory / "ordering"
            assert all(
                (ranking / setting / name).is_file()
                for setting in ("A", "B")
                for name in ("rankings.jsonl", "random-orders.json", "features.jsonl")
            )
            assert spec.buggy_expression in (repo / f"{spec.module}.py").read_text()
            if self.positive:
                failures = {spec.test_id, spec.probe_id}
        reports = {
            node: [["setup", "passed", 0.001], ["call", "failed" if node in failures else "passed", 0.003],
                   ["teardown", "passed", 0.001]]
            for node in fixed_nodes
        }
        (output / "tests.json").write_text(json.dumps({"collected": fixed_nodes, "reports": reports}))
        if ".coverage" in artifacts:
            (output / ".coverage").write_bytes(b"simulated")
        return SandboxResult(SandboxStatus.COMPLETED, int(bool(failures)), "", "")


def test_toy_pipeline_persists_rankings_before_changed_run_and_reports(tmp_path):
    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    runner = ScriptedRunner(case)
    outcome = run_case(runner, case, "run")
    assert runner.calls == ["baseline-1", "baseline-2", "baseline-3", "fixed-tests", "coverage", "changed-tests"]
    assert outcome.exclusion is None
    assert outcome.label_counts == {"A": 1, "B": 2}
    assert outcome.metrics["A"]["coverage-based"].apfd == pytest.approx(1 - 0.5 / 12)
    orders = json.loads((case.directory / "ordering" / "A" / "random-orders.json").read_text())
    assert len(orders) == 1_000
    n = len(orders[0])
    random_scores = [1 - Fraction(order.index(spec.test_id) + 1, n) + Fraction(1, 2 * n) for order in orders]
    expected = sum(random_scores) / len(orders)
    assert expected != random_scores[0]
    assert outcome.metrics["A"]["random"].apfd == expected
    assert set(outcome.metrics["A"]) == {"random", "changed-file", "coverage-based"}
    assert json.loads((case.directory / "labels.json").read_text())["A"][spec.test_id]
    report_dir = tmp_path / "report"
    report_dir.mkdir()
    write_report(report_dir, "run", REVISION, IMAGE_ID, [outcome], dirty=False, k=3, budget_s=0.01, bootstrap_seed=953)
    report = (report_dir / "REPORT.md").read_text()
    assert "TOY DATA" in report
    assert "Setting A" in report and "Setting B" in report
    assert case.identity.fixed_commit in report and case.identity.buggy_commit in report
    assert (report_dir / "results.csv").is_file()


def test_source_only_reverse_uses_buggy_revision_for_setting_a(tmp_path):
    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    source_patch = subprocess.run(
        ["git", f"--git-dir={case.directory / 'git'}", "diff", "--no-ext-diff",
         "--no-textconv", case.identity.buggy_commit, case.identity.fixed_commit,
         "--", f"{spec.module}.py"],
        cwd=case.fixed, env=git_environment(), check=True, capture_output=True, timeout=30,
    ).stdout
    case.patch.write_bytes(source_patch)

    outcome = run_case(ScriptedRunner(case), case, "source-only")

    assert outcome.exclusion is None, outcome.details
    assert outcome.applied
    assert (case.directory / "reversed" / "test_new_probe.py").is_file()
    assert outcome.baseline.settings == {
        "A": spec.preexisting_tests,
        "B": tuple(sorted((*spec.preexisting_tests, spec.probe_id))),
    }
    assert outcome.label_counts == {"A": 1, "B": 2}
    receipt = json.loads((case.directory / "reproduction.json").read_text())
    assert receipt["preserved_fixed_test_paths"] == ["test_new_probe.py"]


@pytest.mark.parametrize("damage, filename", [
    ("changed", "toy0.py"),
    ("missing", "test_toy0.py"),
    ("untracked", "conftest.py"),
    ("mode", "toy0.py"),
    ("link", "test_toy0.py"),
])
def test_pinned_snapshots_are_checked_before_sandbox(tmp_path, damage, filename):
    case = create_case(toy_cases()[0], tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    if damage == "changed":
        path = case.fixed / filename
        path.write_bytes(path.read_bytes().replace(b"return", b"assert", 1))
    elif damage == "missing":
        (case.buggy_reference / filename).unlink()
    elif damage == "untracked":
        (case.fixed / filename).write_text("# untracked test configuration\n")
    elif damage == "mode":
        (case.fixed / filename).chmod(0o755)
    else:
        path = case.buggy_reference / filename
        path.unlink()
        path.symlink_to(case.fixed / filename)
    runner = ScriptedRunner(case)

    outcome = run_case(runner, case, "invalid-input")

    assert outcome.exclusion == "suite unstable"
    assert filename in outcome.details
    assert outcome.applied is None
    assert runner.calls == []
    assert not (case.directory / "ordering").exists()


def test_successful_apply_cannot_substitute_a_different_bug(tmp_path):
    spec = toy_cases()[0]
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    patch = case.patch.read_text()
    substitute = patch.replace(f"-    return {spec.buggy_expression}\n", "-    return -999\n", 1)
    assert substitute != patch
    case.patch.write_text(substitute)

    class NoChangedTestsRunner(ScriptedRunner):
        def run(self, command, repo, output, **kwargs):
            assert output.name != "changed-tests"
            return super().run(command, repo, output, **kwargs)

    outcome = run_case(NoChangedTestsRunner(case), case, "wrong-reversal")

    assert outcome.applied is True
    assert outcome.exclusion == "patch did not apply"
    assert f"{spec.module}.py" in outcome.details
    assert not (case.directory / "ordering").exists()


def test_case_applies_and_hashes_the_patch_captured_before_the_run(tmp_path):
    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    digest = hashlib.sha256(case.patch.read_bytes()).hexdigest()

    class ReplacePatchRunner(ScriptedRunner):
        def run(self, command, repo, output, **kwargs):
            if output.name == "baseline-1":
                case.patch.write_text("different patch\n")
            return super().run(command, repo, output, **kwargs)

    outcome = run_case(ReplacePatchRunner(case), case, "captured-patch")

    assert outcome.exclusion is None, outcome.details
    assert outcome.label_counts == {"A": 1, "B": 2}
    receipt = json.loads((case.directory / "reproduction.json").read_text())
    assert receipt == {
        "run_id": "captured-patch",
        "case_id": spec.case_id,
        "fixed_commit": case.identity.fixed_commit,
        "buggy_commit": case.identity.buggy_commit,
        "patch_sha256": digest,
        "preserved_fixed_test_paths": [],
    }


def test_pipeline_seals_fixed_only_features_before_reading_real_outcome_paths(tmp_path, monkeypatch):
    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    labels = case.directory / "labels.json"
    changed = case.directory / "observations" / "changed-tests"
    changed.mkdir(parents=True)
    labels.write_text('{"A": {"stale": true}}')
    (changed / "tests.json").write_text('{"collected": ["stale"], "reports": {}}')
    (changed / "execution.json").write_text('{"status": "stale"}')
    allowed = False
    saved_features = {}

    def deny_outcome_reads(opener):
        def checked(file, *args, **kwargs):
            if not allowed and not isinstance(file, int):
                path = Path(os.fsdecode(file)).resolve()
                if path == labels or path.is_relative_to(changed):
                    pytest.fail(f"opened a changed outcome before rankings were saved: {path.name}")
            return opener(file, *args, **kwargs)
        return checked

    for module in (builtins, io, os):
        monkeypatch.setattr(module, "open", deny_outcome_reads(module.open))

    class OutcomeProbeRunner(ScriptedRunner):
        def run(self, command, repo, output, **kwargs):
            nonlocal allowed
            if output == changed:
                stored = json.loads((case.directory / "rank-inputs.json").read_text())
                assert stored["base_commit"] == case.identity.fixed_commit
                coverage = case.directory / "observations" / "coverage" / "coverage.json"
                history = case.directory / "tests.jsonl"
                assert stored["coverage_sha256"] == hashlib.sha256(coverage.read_bytes()).hexdigest()
                assert stored["test_history_sha256"] == hashlib.sha256(history.read_bytes()).hexdigest()
                for setting in ("A", "B"):
                    path = case.directory / "ordering" / setting / "features.jsonl"
                    saved_features[path] = path.read_bytes()
                    ids = list(spec.preexisting_tests)
                    if setting == "B":
                        ids.append(spec.probe_id)
                    expected = []
                    for test_id in sorted(ids):
                        matches = test_id.startswith(f"test_{spec.module}.py::") or test_id == spec.probe_id
                        expected.append({
                            "case_id": spec.case_id, "setting": setting, "test_id": test_id,
                            "path_match": matches, "import_match": matches,
                            "covered_changed_lines": int(test_id in (spec.test_id, spec.probe_id)),
                            "label": None,
                        })
                    assert [json.loads(row) for row in saved_features[path].splitlines()] == expected
                labels.unlink()
                (changed / "tests.json").unlink()
                (changed / "execution.json").unlink()
                changed.rmdir()
                allowed = True
            return super().run(command, repo, output, **kwargs)

    outcome = run_case(OutcomeProbeRunner(case), case, "run")
    assert outcome.exclusion is None and outcome.label_counts == {"A": 1, "B": 2}
    assert len(saved_features) == 2
    assert all(path.read_bytes() == data for path, data in saved_features.items())


def test_zero_positive_case_keeps_undefined_rows_for_both_settings(tmp_path):
    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    outcome = run_case(ScriptedRunner(case, positive=False), case, "run")
    assert outcome.exclusion == "no failing test"
    assert outcome.label_counts == {"A": 0, "B": 0}
    write_report(tmp_path, "run", REVISION, IMAGE_ID, [outcome], dirty=False,
                 k=3, budget_s=0.01, bootstrap_seed=953)
    with (tmp_path / "results.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 6
    assert {row["setting"] for row in rows} == {"A", "B"}
    assert all(row["positives"] == "0" and not row["apfd"] for row in rows)
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["zero_positive_cases"] == {"A": 1, "B": 1}
    assert report["summaries"]["A"]["random"]["apfd"] is None
    assert report["paired_apfd"] == {"A": [], "B": []}


@pytest.mark.parametrize("positive, reason", [(True, None), (False, "no failing test")])
def test_case_evidence_measures_wall_time_and_saved_artifacts(tmp_path, monkeypatch, positive, reason):
    from mergelens.bench import case as case_pipeline

    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE_ID, LOCK_HASH)
    clock = iter(index * 0.25 for index in range(30))
    monkeypatch.setattr(case_pipeline, "time", SimpleNamespace(monotonic=lambda: next(clock)))

    outcome = run_case(ScriptedRunner(case, positive=positive), case, "measured-case")

    assert outcome.exclusion == reason
    commands = list((case.directory / "observations").rglob("execution.json"))
    assert len(commands) == 6
    assert all(json.loads(path.read_text())["elapsed_s"] == 0.25 for path in commands)
    artifacts = [
        path for folder in ("observations", "ordering")
        for path in (case.directory / folder).rglob("*") if path.is_file()
    ]
    artifacts.extend(case.directory / name for name in (
        "reproduction.json", "rank-inputs.json", "tests.jsonl", "labels.json",
    ))
    if reason:
        artifacts.append(case.directory / "exclusion.json")
    assert json.loads((case.directory / "case-evidence.json").read_text()) == {
        "run_id": "measured-case",
        "case_id": spec.case_id,
        "status": "accepted" if reason is None else "excluded",
        "exclusion_reason": reason,
        "case_elapsed_s": 3.25,
        "sandbox_elapsed_s": 1.5,
        "artifact_bytes": sum(len(path.read_bytes()) for path in artifacts),
    }


def staged_fixture(tmp_path):
    from mergelens.bench.case import StagedCase

    spec = next(case for case in toy_cases() if case.add_probe)
    lockfile = tmp_path / "environment.lock"
    lockfile.write_bytes(b"generated fixture lock\n")
    lock_hash = hashlib.sha256(lockfile.read_bytes()).hexdigest()
    source = create_case(spec, tmp_path / "inputs", REVISION, IMAGE_ID, lock_hash)
    identity = replace(source.identity, case_id="generated-1", source="generated", project="fixture")
    case = StagedCase(
        identity=identity, directory=tmp_path / "output",
        repository=source.directory / "git", fixed=source.fixed,
        buggy_reference=source.buggy_reference, patch=source.patch,
        required_test_files=("test_new_probe.py",),
        preserve_test_files=("test_new_probe.py",),
    )
    return source, case, lockfile


@pytest.mark.parametrize("positive", [True, False])
def test_staged_pilot_records_the_case_outcome_without_toy_metadata(tmp_path, positive):
    from mergelens.bench.manifest import read_manifest
    from mergelens.bench.pilot import run_staged_pilot
    from mergelens.bench.records import RunRecord, read_records

    source, case, lockfile = staged_fixture(tmp_path)
    configure = replace(source, directory=case.directory)
    runner = ScriptedRunner(configure, positive=positive)

    outcome = run_staged_pilot(runner, case, run_id="generated-pilot", revision=REVISION, lockfile=lockfile)

    assert runner.calls == ["baseline-1", "baseline-2", "baseline-3", "fixed-tests", "coverage", "changed-tests"]
    assert outcome.exclusion == (None if positive else "no failing test")
    assert outcome.label_counts == {"A": int(positive), "B": 2 * int(positive)}
    [manifest] = read_manifest(case.directory / "cases.jsonl")
    assert manifest.case_id == "generated-1"
    assert manifest.project == "fixture" and manifest.source == "generated"
    assert manifest.fixed_commit == case.identity.fixed_commit and manifest.buggy_commit == case.identity.buggy_commit
    assert manifest.image_digest == IMAGE_ID and manifest.lockfile_hash == case.identity.lockfile_hash
    assert manifest.status == ("accepted" if positive else "excluded")
    assert manifest.exclusion_reason == outcome.exclusion
    [run] = read_records(case.directory / "run.jsonl", RunRecord)
    assert run.run_id == "generated-pilot" and run.git_commit == REVISION
    assert run.start_time <= run.end_time
    assert not (source.directory / "observations").exists()
    with pytest.raises(FileExistsError):
        run_staged_pilot(runner, case, run_id="duplicate-output", revision=REVISION, lockfile=lockfile)


def test_confirmatory_case_binds_exact_plan_and_replays_relative_cutoffs(tmp_path):
    from mergelens.bench.pilot import run_staged_benchmark
    from mergelens.bench.records import RunRecord, read_records
    from mergelens.report.case import CaseReportError, write_case_report

    plan = Path(__file__).resolve().parents[1] / "docs/analysis-plan.md"
    source, case, lockfile = staged_fixture(tmp_path)
    runner = ScriptedRunner(replace(source, directory=case.directory))
    outcome = run_staged_benchmark(runner, case, run_id="planned-fixture", revision=REVISION,
                                   lockfile=lockfile, planfile=plan)
    [run] = read_records(case.directory / "run.jsonl", RunRecord)
    assert run.plan_hash == hashlib.sha256(plan.read_bytes()).hexdigest()
    assert (case.directory / "analysis-plan.md").read_bytes() == plan.read_bytes()
    report = write_case_report(case.directory, tmp_path / "report")
    payload = json.loads((report / "report.json").read_bytes())
    assert payload["cutoffs"]["provisional"] is False
    assert payload["cutoffs"]["by_setting"]["B"]["k"] == 2
    assert payload["source_run"]["plan_hash"] == run.plan_hash
    assert payload["settings"]["B"]["rankers"]["coverage-based"]["metrics"]["recall_at_k"] == (
        outcome.metrics["B"]["coverage-based"].recall_at_k
    )
    assert payload["cost"]["ranking_elapsed_s"] >= 0
    (case.directory / "analysis-plan.md").write_bytes(b"altered archived plan")
    with pytest.raises(CaseReportError, match="plan.*hash"):
        write_case_report(case.directory, tmp_path / "tampered-report")


def test_confirmatory_case_rejects_changed_plan_before_running(tmp_path):
    from mergelens.bench.pilot import run_staged_benchmark

    source, case, lockfile = staged_fixture(tmp_path)
    runner = ScriptedRunner(replace(source, directory=case.directory))
    planfile = tmp_path / "analysis-plan.md"
    planfile.write_text("Changed endpoint\n", encoding="utf-8")
    with pytest.raises(ValueError, match="plan.*hash"):
        run_staged_benchmark(runner, case, run_id="invalid-plan", revision=REVISION,
                             lockfile=lockfile, planfile=planfile)
    assert runner.calls == []
    assert not case.directory.exists()


def test_staged_pilot_requires_the_regression_module_in_fixed_collection(tmp_path):
    from mergelens.bench.manifest import read_manifest
    from mergelens.bench.pilot import run_staged_pilot

    source, case, lockfile = staged_fixture(tmp_path)
    # The file exists in the pinned tree, but the runner never collects it.
    case = replace(case, required_test_files=(f"{source.spec.module}.py",), preserve_test_files=())
    runner = ScriptedRunner(replace(source, directory=case.directory))

    outcome = run_staged_pilot(runner, case, run_id="missing-module", revision=REVISION, lockfile=lockfile)

    assert outcome.exclusion == "suite unstable"
    assert case.required_test_files[0] in outcome.details
    assert "changed-tests" not in runner.calls
    assert not (case.directory / "ordering").exists()
    [manifest] = read_manifest(case.directory / "cases.jsonl")
    assert manifest.status == "excluded" and manifest.reverse_patch_applies is None


def test_staged_analysis_fixtures_must_be_tracked_and_unchanged(tmp_path):
    from mergelens.bench.pilot import run_staged_pilot

    source, case, lockfile = staged_fixture(tmp_path)
    case = replace(case, analysis_fixtures=(f"{source.spec.module}.py",))
    runner = ScriptedRunner(replace(source, directory=case.directory))
    outcome = run_staged_pilot(runner, case, run_id="invalid-fixture",
                               revision=REVISION, lockfile=lockfile)
    assert outcome.exclusion == "suite unstable"
    assert case.analysis_fixtures[0] in outcome.details
    assert runner.calls == []


def test_staged_pilot_rejects_unknown_preserved_test_data_before_running(tmp_path):
    from mergelens.bench.pilot import run_staged_pilot

    source, case, lockfile = staged_fixture(tmp_path)
    case = replace(case, preserve_test_data=(("missing-data.py", ("test_new_probe.py::test_new_probe",)),))
    runner = ScriptedRunner(replace(source, directory=case.directory))
    outcome = run_staged_pilot(runner, case, run_id="invalid-test-data", revision=REVISION, lockfile=lockfile)
    assert outcome.exclusion == "suite unstable"
    assert "Preserved test data must be tracked in the fixed revision" in outcome.details
    assert runner.calls == []


@pytest.mark.parametrize("invalid, message", [
    ("image", "exact local image ID"),
    ("lock", "lockfile hash"),
    ("lock-type", "regular file"),
    ("patch-type", "regular file"),
    ("identity", "project"),
    ("output", "disjoint"),
    ("output-link", "fresh directory"),
])
def test_staged_pilot_refuses_invalid_environment_or_output_before_running(tmp_path, invalid, message):
    from mergelens.bench.pilot import run_staged_pilot

    source, case, lockfile = staged_fixture(tmp_path)
    if invalid == "image":
        case = replace(case, identity=replace(case.identity, image_digest="mergelens-base:py311"))
    elif invalid == "lock":
        lockfile.write_bytes(b"changed after pinning\n")
    elif invalid == "lock-type":
        lockfile = tmp_path
    elif invalid == "patch-type":
        case = replace(case, patch=source.directory)
    elif invalid == "identity":
        case = replace(case, identity=replace(case.identity, project=""))
    elif invalid == "output-link":
        case.directory.symlink_to(tmp_path / "unexpected-output")
    else:
        case = replace(case, directory=case.fixed / "results")
    runner = ScriptedRunner(replace(source, directory=case.directory))

    with pytest.raises(ValueError, match=message):
        run_staged_pilot(runner, case, run_id="invalid-input", revision=REVISION, lockfile=lockfile)

    assert not runner.calls and not case.directory.exists()


@pytest.mark.sandbox
def test_live_toy_pipeline_reproduces_one_regression(tmp_path):
    runner = SandboxRunner()
    spec = next(case for case in toy_cases() if case.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, runner.image_id(), LOCK_HASH)
    outcome = run_case(runner, case, "docker-test")
    assert outcome.exclusion is None, outcome.details
    assert outcome.label_counts == {"A": 1, "B": 2}
    assert outcome.metrics["A"]["coverage-based"].recall_at_k == 1


@pytest.mark.parametrize("positive", [True, False])
def test_staged_report_replays_saved_metrics_and_exclusions(tmp_path, positive):
    from mergelens.bench.pilot import run_staged_pilot
    from mergelens.report.case import write_case_report

    source, case, lockfile = staged_fixture(tmp_path)
    runner = ScriptedRunner(replace(source, directory=case.directory), positive=positive)
    outcome = run_staged_pilot(runner, case, run_id="report-fixture", revision=REVISION, lockfile=lockfile)
    commands = runner.calls[:]
    destination = write_case_report(case.directory, tmp_path / "export")
    again = write_case_report(case.directory, tmp_path / "repeat")
    report = json.loads((destination / "report.json").read_text())

    assert report["data"] == "TOY DATA" and report["source_run"]["run_id"] == "report-fixture"
    assert report["case"]["status"] == ("accepted" if positive else "excluded")
    assert report["case"]["fixed_commit"] == case.identity.fixed_commit
    assert report["case"]["image_digest"] == IMAGE_ID
    for setting, details in report["settings"].items():
        assert details["positives"] == outcome.label_counts[setting]
        for name, result in details["rankers"].items():
            expected = outcome.metrics[setting][name]
            actual = result["metrics"]
            assert actual["apfd"] == (float(expected.apfd) if expected.apfd is not None else None)
            assert actual["recall_at_k"] == expected.recall_at_k
            assert actual["time_to_first_s"] == expected.time_to_first_s
            assert all(result["ranking"]["reasons"])
        assert details["rankers"]["random"]["sample_count"] == 1000
    assert report["exclusion_detail"] == (None if positive else outcome.details)
    markdown = (destination / "REPORT.md").read_text()
    assert "TOY DATA" in markdown and "PROVISIONAL" in markdown and "report.json" in markdown
    assert all((destination / name).read_bytes() == (again / name).read_bytes()
               for name in ("REPORT.md", "report.json"))
    assert runner.calls == commands
    with pytest.raises(FileExistsError):
        write_case_report(case.directory, destination)


def test_staged_report_keeps_earlier_exclusion_without_fabricating_scores(tmp_path):
    from mergelens.bench.pilot import run_staged_pilot
    from mergelens.report.case import write_case_report

    source, case, lockfile = staged_fixture(tmp_path)
    case = replace(case, required_test_files=(f"{source.spec.module}.py",))
    runner = ScriptedRunner(replace(source, directory=case.directory))
    outcome = run_staged_pilot(runner, case, run_id="before-labels", revision=REVISION, lockfile=lockfile)
    assert outcome.exclusion == "suite unstable"
    report = json.loads((write_case_report(case.directory, tmp_path / "report") / "report.json").read_text())
    assert report["case"]["exclusion_reason"] == "suite unstable"
    assert report["exclusion_detail"] == outcome.details
    assert report["settings"] == {} and report["reproduction"] is None


@pytest.mark.parametrize("damage", ["completion", "identity", "labels", "random", "history"])
def test_staged_report_rejects_inconsistent_archives(tmp_path, damage):
    from mergelens.bench.pilot import run_staged_pilot
    from mergelens.report.case import CaseReportError, write_case_report

    source, case, lockfile = staged_fixture(tmp_path)
    runner = ScriptedRunner(replace(source, directory=case.directory))
    run_staged_pilot(runner, case, run_id="original", revision=REVISION, lockfile=lockfile)
    if damage == "completion":
        (case.directory / "run.jsonl").unlink()
    elif damage == "identity":
        path = case.directory / "ordering/A/rankings.jsonl"
        path.write_text(path.read_text().replace('"original"', '"other-run"', 1))
    elif damage == "labels":
        path = case.directory / "labels.json"
        labels = json.loads(path.read_text())
        labels["B"].pop(source.spec.probe_id)
        path.write_text(json.dumps(labels))
    elif damage == "random":
        path = case.directory / "ordering/A/random-orders.json"
        orders = json.loads(path.read_text())
        orders.pop()
        path.write_text(json.dumps(orders))
    else:
        path = case.directory / "tests.jsonl"
        lines = path.read_text().splitlines()
        changed = json.loads(lines[0])
        changed["duration_s"] += 0.25
        lines[0] = json.dumps(changed)
        path.write_text("\n".join(lines) + "\n")
    with pytest.raises(CaseReportError):
        write_case_report(case.directory, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()
