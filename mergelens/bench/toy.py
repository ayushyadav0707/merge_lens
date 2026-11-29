"""Generate and benchmark 12 deterministic toy regressions in the Docker sandbox."""

import hashlib
import json
import random
import shutil
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from mergelens.analysis import describe_reverse_change
from mergelens.analysis.revisions import RevisionError, revision_files, verify_snapshot
from mergelens.bench.adapters import ToyAdapter
from mergelens.bench.collection import CollectionError, collect_fixed, collect_observations
from mergelens.bench.labelling import Baseline, calibrate, classify, label_reversed, stage_label_checkout
from mergelens.bench.records import RunRecord, TestRecord, append_record
from mergelens.bench.reproduce import CaseIdentity, git_environment, reproduce
from mergelens.evalkit import Metrics, mean_metrics, score_order
from mergelens.features import RankingTest
from mergelens.features.stored import save_benchmark_inputs
from mergelens.rankers import reveal_after_rank, save_rankings
from mergelens.report.toy import write_report
from mergelens.runner import CASE_TIMEOUT, SandboxError, SandboxRunner

TOY_SEED = 773
RANK_SEED = 417
BOOTSTRAP_SEED = 953
TOP_K = 3
BUDGET_S = 0.01
ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "tests" / "fixtures" / ".pytest_cache" / "toy-runs"

_TARGETS = tuple((f"toy{module}", f"op{slot}") for module in range(4) for slot in range(3))
_PREEXISTING = tuple(f"test_{module}.py::test_{function}" for module, function in _TARGETS)


def _offset(module: str, function: str) -> int:
    return 2 + _TARGETS.index((module, function))


@dataclass(frozen=True)
class ToySpec:
    case_id: str
    module: str
    function: str
    buggy_expression: str
    add_probe: bool

    @property
    def test_id(self) -> str:
        return f"test_{self.module}.py::test_{self.function}"

    @property
    def preexisting_tests(self) -> tuple[str, ...]:
        return _PREEXISTING

    @property
    def probe_id(self) -> str:
        return "test_new_probe.py::test_probe"


def toy_cases(seed: int = TOY_SEED) -> tuple[ToySpec, ...]:
    targets = list(_TARGETS)
    random.Random(seed).shuffle(targets)
    cases = []
    for index, (module, function) in enumerate(targets):
        offset = _offset(module, function)
        mutations = (f"value + {offset + 1}", f"value - {offset}",
                     f"value * {offset}", f"{offset} - value")
        cases.append(ToySpec(f"toy-{index + 1:02}", module, function, mutations[index % 4], bool(index % 2)))
    return tuple(cases)


@dataclass(frozen=True)
class PreparedCase:
    spec: ToySpec
    identity: CaseIdentity
    directory: Path
    fixed: Path
    buggy_reference: Path
    patch: Path


@dataclass(frozen=True)
class CaseOutcome:
    case: PreparedCase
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


def _git(args: list[str], directory: Path, env: dict[str, str]) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=directory, env=env, check=True, capture_output=True, timeout=30,
    ).stdout


def _source(module: str, spec: ToySpec, *, buggy: bool) -> str:
    sections = []
    for slot in range(3):
        function = f"op{slot}"
        expression = f"value + {_offset(module, function)}"
        if buggy and (module, function) == (spec.module, spec.function):
            expression = spec.buggy_expression
        sections.append(f"def {function}(value):\n    return {expression}\n")
    return "\n\n".join(sections)


def create_case(
    spec: ToySpec, directory: Path, revision: str, image_id: str | None, lock_hash: str,
) -> PreparedCase:
    directory = directory.resolve()
    fixed = directory / "fixed"
    buggy_reference = directory / "buggy"
    buggy_reference.mkdir(parents=True)
    metadata = directory / "git"
    env = git_environment() | {
        "GIT_AUTHOR_NAME": "MergeLens Toy", "GIT_AUTHOR_EMAIL": "toy@mergelens.invalid",
        "GIT_COMMITTER_NAME": "MergeLens Toy", "GIT_COMMITTER_EMAIL": "toy@mergelens.invalid",
        "GIT_AUTHOR_DATE": "2024-01-01T00:00:00+00:00", "GIT_COMMITTER_DATE": "2024-01-01T00:00:00+00:00",
    }
    _git(["init", "--quiet", "--bare", "--object-format=sha1", "--template=", "--initial-branch=main",
          str(metadata)], directory, env)
    scope = [f"--git-dir={metadata}"]

    def commit(stage: str, checkout: Path) -> str:
        worktree = [*scope, f"--work-tree={checkout}"]
        _git([*worktree, "add", "--all"], checkout, env)
        _git([*worktree, "commit", "--quiet", "--no-gpg-sign", "--no-verify",
              "-m", f"{spec.case_id} {stage}"], checkout, env)
        return _git([*worktree, "rev-parse", "HEAD"], checkout, env).decode("ascii").strip()

    for module in sorted({module for module, _ in _TARGETS}):
        _write_text(buggy_reference / f"{module}.py", _source(module, spec, buggy=True))
        tests = [f"import {module}"]
        for slot in range(3):
            function = f"op{slot}"
            tests.append(f"def test_{function}():\n    assert {module}.{function}(7) == {7 + _offset(module, function)}")
        _write_text(buggy_reference / f"test_{module}.py", "\n\n\n".join(tests) + "\n")
    buggy_commit = commit("buggy", buggy_reference)
    shutil.copytree(buggy_reference, fixed)
    (fixed / f"{spec.module}.py").write_text(_source(spec.module, spec, buggy=False), encoding="utf-8", newline="\n")
    if spec.add_probe:
        _write_text(
            fixed / "test_new_probe.py",
            f"from {spec.module} import {spec.function}\n\n\n"
            f"def test_probe():\n    assert {spec.function}(11) == {11 + _offset(spec.module, spec.function)}\n",
        )
    fixed_commit = commit("fixed", fixed)
    patch = directory / "fix.patch"
    with patch.open("xb") as output:
        output.write(_git(
            [*scope, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
             "--src-prefix=a/", "--dst-prefix=b/", buggy_commit, fixed_commit, "--"], fixed, env,
        ))
    identity = CaseIdentity(
        spec.case_id, "toy", revision, "toy", fixed_commit, buggy_commit, "3.11", lock_hash, image_id,
    )
    return PreparedCase(spec, identity, directory, fixed, buggy_reference, patch)


class _CaseRunner:
    def __init__(self, runner: SandboxRunner, image_id: str):
        self.runner = runner
        self.image_id = image_id
        self.started_at = time.monotonic()
        self.deadline = self.started_at + CASE_TIMEOUT
        self.sandbox_elapsed_s = 0.0

    def run(self, command, repo, output, **kwargs):
        started = time.monotonic()
        left = self.deadline - started
        if left <= 0:
            raise CollectionError("timeout", "case reached its wall-clock limit")
        result = self.runner.run(command, repo, output, timeout_s=left, image=self.image_id, **kwargs)
        elapsed_s = time.monotonic() - started
        self.sandbox_elapsed_s += elapsed_s
        _write_json(output / "execution.json", {
            "command": command, "status": result.status.value, "returncode": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr, "elapsed_s": elapsed_s,
        })
        return result


def run_case(runner: SandboxRunner, case: PreparedCase, run_id: str) -> CaseOutcome:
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
    exclusion, details = None, ""
    try:
        try:
            repository = directory / "git"
            fixed_files = revision_files(repository, case.identity.fixed_commit)
            buggy_files = revision_files(repository, case.identity.buggy_commit)
            verify_snapshot(case.fixed, fixed_files)
            verify_snapshot(case.buggy_reference, buggy_files)
            patch = case.patch.read_bytes()
        except (RevisionError, OSError) as error:
            raise CollectionError("suite unstable", f"could not verify case inputs: {error}") from error
        fixed_runs = [
            collect_observations(timed, case.fixed, observations / f"baseline-{index}")
            for index in range(1, 4)
        ]
        collection = collect_fixed(timed, case.fixed, observations)
        reversed_source = directory / "reversed"
        reproduced = reproduce(case.fixed, patch, reversed_source)
        applied = reproduced.applied
        if not applied:
            raise CollectionError("patch did not apply", reproduced.details)
        # A source-only patch may leave original fixed test modules in place.
        test_ids = (*case.spec.preexisting_tests, case.spec.probe_id)
        test_paths = {test.partition("::")[0] for test in test_ids}
        fixed_tests = {path: fixed_files[path] for path in test_paths & fixed_files.keys()}
        try:
            preserved = verify_snapshot(reversed_source, buggy_files, alternates=fixed_tests)
        except (RevisionError, OSError) as error:
            raise CollectionError(
                "patch did not apply", f"reverse patch did not reproduce the buggy commit: {error}",
            ) from error
        _write_json(directory / "reproduction.json", {
            "run_id": run_id,
            "case_id": case.identity.case_id,
            "fixed_commit": case.identity.fixed_commit,
            "buggy_commit": case.identity.buggy_commit,
            "patch_sha256": hashlib.sha256(patch).hexdigest(),
            "preserved_fixed_test_paths": preserved,
        })
        baseline = classify(case.identity.case_id, fixed_runs, case.fixed, case.buggy_reference)
        records = baseline.records
        if not baseline.stable:
            raise CollectionError("suite unstable", "the case has no stable tests")
        records = calibrate(baseline, collection.observations)
        save_benchmark_inputs(directory, case.identity.fixed_commit, records)
        change = describe_reverse_change(case.fixed, patch.decode("utf-8"))
        signals = {
            record.test_id: RankingTest(record, collection.lines[record.test_id])
            for record in records if record.stable
        }
        settings = {
            setting: tuple(signals[test] for test in tests) for setting, tests in baseline.settings.items()
        }
        receipt = save_rankings(directory / "ordering", run_id, case.identity.case_id, change, settings,
                                seed=RANK_SEED)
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
            scores = {}
            for ranking in entries:
                orders = receipt.random_orders[setting] if ranking.ranker == "random" else (ranking.ordered_test_ids,)
                scores[ranking.ranker] = mean_metrics(
                    score_order(order, labels[setting], durations, k=TOP_K, budget_s=BUDGET_S) for order in orders
                )
            metrics[setting] = scores
        if label_counts["B"] == 0:
            raise CollectionError("no failing test", "none of the stable tests failed on reversed source")
    except CollectionError as error:
        exclusion, details = error.reason, str(error)
        _write_json(directory / "exclusion.json", {"reason": exclusion, "details": details})
    elapsed_s = time.monotonic() - timed.started_at
    _write_json(directory / "case-evidence.json", {
        "run_id": run_id,
        "case_id": case.identity.case_id,
        "status": "accepted" if exclusion is None else "excluded",
        "exclusion_reason": exclusion,
        "case_elapsed_s": elapsed_s,
        "sandbox_elapsed_s": timed.sandbox_elapsed_s,
        "artifact_bytes": _case_artifact_bytes(directory),
    })
    return CaseOutcome(case, applied, baseline, records, label_counts, metrics, exclusion, details)


def run_benchmark(runner: SandboxRunner) -> Path:
    from mergelens.bench.manifest import append_case

    adapter = ToyAdapter()
    image_id = runner.image_id()
    scope = ["--no-optional-locks", "--git-dir=.git", "--work-tree=."]
    env = git_environment()
    revision = _git([*scope, "rev-parse", "HEAD"], ROOT, env).decode("ascii").strip()
    dirty = bool(_git([*scope, "status", "--porcelain"], ROOT, env))
    requirements = ROOT / "mergelens" / "runner" / "requirements.txt"
    lock_hash = hashlib.sha256(requirements.read_bytes()).hexdigest()
    start = datetime.now(UTC).isoformat()
    run_id = uuid.uuid4().hex
    directory = RUNS / run_id
    directory.mkdir(parents=True)
    seeds = {"toy": TOY_SEED, "random": RANK_SEED, "bootstrap": BOOTSTRAP_SEED}
    _write_json(directory / "invocation.json", {
        "run_id": run_id, "git_commit": revision, "dirty_tree": dirty, "image_id": image_id,
        "plan_hash": None, "seeds": seeds, "start_time": start, "case_lockfile_hash": lock_hash,
    })
    outcomes = []
    for spec in toy_cases():
        case = create_case(spec, directory / spec.case_id, revision, image_id, lock_hash)
        outcome = run_case(runner, case, run_id)
        record, _ = adapter.adapt(outcome)
        append_case(directory / "cases.jsonl", record)
        history = case.directory / "tests.jsonl"
        # Preserve diagnostic history for cases excluded before input publication.
        if not history.exists():
            for record in outcome.records:
                append_record(history, record)
        outcomes.append(outcome)
    write_report(
        directory, run_id, revision, image_id, outcomes, dirty=dirty, k=TOP_K, budget_s=BUDGET_S,
        bootstrap_seed=BOOTSTRAP_SEED,
    )
    append_record(directory / "run.jsonl", RunRecord(run_id, revision, None, seeds, start, datetime.now(UTC).isoformat()))
    return directory


def main() -> int:
    try:
        directory = run_benchmark(SandboxRunner())
    except SandboxError as error:
        print(f"TOY DATA benchmark blocked: {error}")
        return 1
    print(f"TOY DATA results written to {directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
