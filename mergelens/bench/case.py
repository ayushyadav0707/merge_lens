"""Run a staged benchmark case without dataset-specific setup."""

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from mergelens.analysis import describe_reverse_change, reverse_changed_lines
from mergelens.analysis.revisions import RevisionError, revision_files, validate_analysis_fixtures, verify_snapshot
from mergelens.bench.collection import CollectionError, collect_fixed, collect_observations
from mergelens.bench.labelling import Baseline, calibrate, classify, label_reversed, stage_label_checkout
from mergelens.bench.plan import frozen_cutoffs
from mergelens.bench.records import TestRecord, append_record
from mergelens.bench.reproduce import CaseIdentity, reproduce
from mergelens.evalkit import Metrics, mean_metrics, score_order
from mergelens.features import RankingTest
from mergelens.features.stored import save_benchmark_inputs
from mergelens.rankers import reveal_after_rank, save_rankings
from mergelens.runner import CASE_TIMEOUT, SandboxRunner

RANK_SEED = 417
TOP_K = 3
BUDGET_S = 0.01


@dataclass(frozen=True, kw_only=True)
class StagedCase:
    """Inputs for a case with both revisions already available locally."""

    identity: CaseIdentity
    directory: Path
    repository: Path
    fixed: Path
    buggy_reference: Path
    patch: Path
    required_test_files: tuple[str, ...] = ()
    suite_modules: tuple[str, ...] = ()
    preserve_test_files: tuple[str, ...] = ()
    analysis_fixtures: tuple[str, ...] = ()
    preserve_test_data: tuple[tuple[str, tuple[str, ...]], ...] = ()
    documentation_symlinks: tuple[str, ...] = ()
    coverage_for_changed_python: bool = False


@dataclass(frozen=True)
class CaseOutcome:
    case: StagedCase
    applied: bool | None
    baseline: Baseline | None
    records: tuple[TestRecord, ...]
    label_counts: dict[str, int]
    metrics: dict[str, dict[str, Metrics]]
    exclusion: str | None
    details: str


def _write_text(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def _write_json(path: Path, data) -> None:
    _write_text(path, json.dumps(data, allow_nan=False, indent=2) + "\n")


def _case_artifact_bytes(directory: Path) -> int:
    paths = [directory / name for name in (
        "reproduction.json", "rank-inputs.json", "tests.jsonl", "labels.json", "exclusion.json",
    )]
    for folder in ("observations", "ordering"):
        paths.extend((directory / folder).rglob("*"))
    return sum(path.stat().st_size for path in paths if path.is_file())


class _CaseRunner:
    def __init__(self, runner: SandboxRunner, image_id: str):
        self.runner = runner
        self.image_id = image_id
        self.started_at = time.monotonic()
        self.deadline = self.started_at + CASE_TIMEOUT
        self.sandbox_elapsed_s = 0.0
        self.fixed_suite_times: list[float] = []

    def run(self, command, repo, output, **kwargs):
        started = time.monotonic()
        left = self.deadline - started
        if left <= 0:
            raise CollectionError("timeout", "case reached its wall-clock limit")
        result = self.runner.run(command, repo, output, timeout_s=left, image=self.image_id, **kwargs)
        elapsed_s = time.monotonic() - started
        self.sandbox_elapsed_s += elapsed_s
        if output.name in {"baseline-1", "baseline-2", "baseline-3"}:
            self.fixed_suite_times.append(elapsed_s)
        _write_json(output / "execution.json", {
            "command": command, "status": result.status.value, "returncode": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr, "elapsed_s": elapsed_s,
        })
        return result


def run_case(runner: SandboxRunner, case: StagedCase, run_id: str, *, frozen: bool = False) -> CaseOutcome:
    image_id = case.identity.image_digest
    if image_id is None:
        raise ValueError("a case requires a local image ID before execution")
    timed = _CaseRunner(runner, image_id)
    directory = case.directory
    observations = directory / "observations"
    applied = None
    baseline = None
    records = ()
    label_counts, metrics = {}, {}
    ranking_elapsed = None
    exclusion, details = None, ""
    expected_test_files = set(case.required_test_files) | set(case.preserve_test_files) | set(case.suite_modules)
    data_files = dict(case.preserve_test_data)
    links = frozenset(case.documentation_symlinks)
    fixed_only_tests = frozenset(test for tests in data_files.values() for test in tests)
    fixtures = frozenset(case.analysis_fixtures) | {path for path in data_files if path.endswith(".py")}
    try:
        try:
            fixed_files = revision_files(case.repository, case.identity.fixed_commit, allowed_symlinks=links)
            buggy_files = revision_files(case.repository, case.identity.buggy_commit, allowed_symlinks=links)
            for path in sorted(links):
                entry = fixed_files.get(path)
                if (not path.startswith("docs/") or not path.endswith((".md", ".rst"))
                        or entry is None or entry[0] is not None or entry != buggy_files.get(path)):
                    raise RevisionError(f"Documentation link must be tracked and unchanged: {path!r}")
            missing = expected_test_files - fixed_files.keys()
            if missing:
                raise RevisionError(f"Test file is absent from the pinned fixed tree: {min(missing)!r}")
            validate_analysis_fixtures(frozenset(case.analysis_fixtures), fixed_files, buggy_files)
            if len(data_files) != len(case.preserve_test_data):
                raise RevisionError("Preserved test data paths must be unique")
            for path, tests in data_files.items():
                if path not in fixed_files:
                    raise RevisionError(f"Preserved test data must be tracked in the fixed revision: {path!r}")
                if fixed_files[path] == buggy_files.get(path) or path in expected_test_files or not tests:
                    raise RevisionError(f"Preserved test data must differ and name its consuming tests: {path!r}")
            verify_snapshot(case.fixed, fixed_files)
            verify_snapshot(case.buggy_reference, buggy_files)
            patch = case.patch.read_bytes()
        except (RevisionError, OSError) as error:
            raise CollectionError("suite unstable", f"could not verify case inputs: {error}") from error
        scope = ()
        if case.coverage_for_changed_python:
            try:
                scope = tuple(sorted(path for path in reverse_changed_lines(patch.decode("utf-8"))
                                     if path.endswith(".py")))
            except ValueError as error:
                raise CollectionError("patch did not apply", f"could not determine coverage export scope: {error}") from error
            if not scope:
                raise CollectionError("suite unstable", "No changed Python files for a scoped coverage export")
        fixed_runs = [
            collect_observations(timed, case.fixed, observations / f"baseline-{index}", modules=case.suite_modules)
            for index in range(1, 4)
        ]
        collection = collect_fixed(timed, case.fixed, observations, include_paths=scope, modules=case.suite_modules)
        for run in (*fixed_runs, collection.observations):
            collected_files = {test.partition("::")[0] for test in run}
            missing = expected_test_files - collected_files
            if missing:
                raise CollectionError("suite unstable", f"Fixed suite did not collect test file {min(missing)!r}")
            collected_fixtures = collected_files & (fixtures | data_files.keys())
            if collected_fixtures:
                raise CollectionError(
                    "suite unstable", f"Cannot ignore a collected test file: {min(collected_fixtures)!r}",
                )
            missing_consumers = fixed_only_tests - run.keys()
            if missing_consumers:
                raise CollectionError(
                    "suite unstable", f"Fixed suite did not collect test data consumer {min(missing_consumers)!r}",
                )
        reversed_source = directory / "reversed"
        if links:
            reproduced = reproduce(case.fixed, patch, reversed_source, verified_symlinks=links)
        else:
            reproduced = reproduce(case.fixed, patch, reversed_source)
        applied = reproduced.applied
        if not applied:
            raise CollectionError("patch did not apply", reproduced.details)
        # A source-only patch may leave original fixed test modules in place.
        fixed_tests = {path: fixed_files[path] for path in set(case.preserve_test_files) | data_files.keys()}
        try:
            preserved = verify_snapshot(reversed_source, buggy_files, alternates=fixed_tests)
        except (RevisionError, OSError) as error:
            raise CollectionError(
                "patch did not apply", f"reverse patch did not reproduce the buggy commit: {error}",
            ) from error
        reverted_test_data = data_files.keys() - set(preserved)
        if reverted_test_data:
            raise CollectionError(
                "patch did not apply", f"reverse patch changed preserved test data: {min(reverted_test_data)!r}",
            )
        reproduction = {
            "run_id": run_id,
            "case_id": case.identity.case_id,
            "fixed_commit": case.identity.fixed_commit,
            "buggy_commit": case.identity.buggy_commit,
            "patch_sha256": hashlib.sha256(patch).hexdigest(),
            "preserved_fixed_test_paths": [path for path in preserved if path not in data_files],
        }
        if data_files:
            reproduction["preserved_fixed_test_data"] = {path: sorted(tests) for path, tests in sorted(data_files.items())}
        if links:
            reproduction["verified_relative_documentation_links"] = sorted(links)
        if scope:
            reproduction["coverage_scope"] = list(scope)
        if case.suite_modules:
            reproduction["suite_modules"] = list(case.suite_modules)
        if fixtures:
            reproduction["analysis_fixtures"] = sorted(fixtures)
        _write_json(directory / "reproduction.json", reproduction)
        baseline = classify(
            case.identity.case_id, fixed_runs, case.fixed, case.buggy_reference, fixed_only_tests=fixed_only_tests,
        )
        records = baseline.records
        if not baseline.stable:
            raise CollectionError("suite unstable", "the case has no stable tests")
        records = calibrate(baseline, collection.observations)
        save_benchmark_inputs(directory, case.identity.fixed_commit, records, coverage_scope=scope)
        ranking_started = time.monotonic() if frozen else None
        try:
            change = describe_reverse_change(case.fixed, patch.decode("utf-8"), ignored_fixtures=fixtures)
        except (SyntaxError, ValueError) as error:
            raise CollectionError("suite unstable", f"could not analyze fixed Python sources: {error}") from error
        signals = {
            record.test_id: RankingTest(record, collection.lines[record.test_id])
            for record in records if record.stable
        }
        settings = {
            setting: tuple(signals[test] for test in tests) for setting, tests in baseline.settings.items()
        }
        receipt = save_rankings(directory / "ordering", run_id, case.identity.case_id, change, settings,
                                seed=RANK_SEED, test_id_ties=frozen)
        if ranking_started is not None:
            ranking_elapsed = time.monotonic() - ranking_started
        label_tree = directory / "label-input"
        stage_label_checkout(case.fixed, reversed_source, label_tree, baseline.stable)
        changed = reveal_after_rank(
            receipt, output=directory / "ordering", run_id=run_id, case_id=case.identity.case_id,
            collect=lambda: collect_observations(
                timed, label_tree, observations / "changed-tests", tests=baseline.stable,
            ),
        )
        labels = label_reversed(baseline, changed)
        _write_json(directory / "labels.json", labels)
        label_counts = {setting: sum(values.values()) for setting, values in labels.items()}
        for setting, entries in receipt.rankings.items():
            durations = {item.record.test_id: item.record.duration_s for item in settings[setting]}
            k, budget_s = frozen_cutoffs(durations) if frozen else (TOP_K, BUDGET_S)
            scores = {}
            for ranking in entries:
                orders = receipt.random_orders[setting] if ranking.ranker == "random" else (ranking.ordered_test_ids,)
                scores[ranking.ranker] = mean_metrics(
                    score_order(order, labels[setting], durations, k=k, budget_s=budget_s) for order in orders
                )
            metrics[setting] = scores
        if label_counts["B"] == 0:
            raise CollectionError("no failing test", "none of the stable tests failed on reversed source")
    except CollectionError as error:
        exclusion, details = error.reason, str(error)
        _write_json(directory / "exclusion.json", {"reason": exclusion, "details": details})
    # Keep diagnostic history for a case excluded before input publication.
    history = directory / "tests.jsonl"
    if not history.exists():
        for record in records:
            append_record(history, record)
    elapsed_s = time.monotonic() - timed.started_at
    cost = {
        "run_id": run_id,
        "case_id": case.identity.case_id,
        "status": "accepted" if exclusion is None else "excluded",
        "exclusion_reason": exclusion,
        "case_elapsed_s": elapsed_s,
        "sandbox_elapsed_s": timed.sandbox_elapsed_s,
        "artifact_bytes": _case_artifact_bytes(directory),
    }
    if ranking_elapsed is not None:
        suite_elapsed = median(timed.fixed_suite_times)
        cost.update(ranking_elapsed_s=ranking_elapsed, fixed_suite_median_s=suite_elapsed,
                    ranking_overhead=ranking_elapsed / suite_elapsed if suite_elapsed else None)
    _write_json(directory / "case-evidence.json", cost)
    return CaseOutcome(case, applied, baseline, records, label_counts, metrics, exclusion, details)
