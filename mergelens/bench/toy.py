"""Generate and benchmark 12 deterministic toy regressions in the Docker sandbox."""

import hashlib
import random
import shutil
import subprocess
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from mergelens.bench.adapters import ToyAdapter
from mergelens.bench.case import (
    BUDGET_S, RANK_SEED, TOP_K, CaseOutcome, StagedCase, _write_json, _write_text, run_case,
)
from mergelens.bench.records import RunRecord, append_record
from mergelens.bench.reproduce import CaseIdentity, git_environment
from mergelens.report.toy import write_report
from mergelens.runner import SandboxError, SandboxRunner

TOY_SEED = 773
BOOTSTRAP_SEED = 953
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
class PreparedCase(StagedCase):
    spec: ToySpec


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
    test_ids = (*spec.preexisting_tests, spec.probe_id) if spec.add_probe else spec.preexisting_tests
    test_files = tuple(sorted({test.partition("::")[0] for test in test_ids}))
    return PreparedCase(
        spec=spec, identity=identity, directory=directory,
        repository=metadata, fixed=fixed, buggy_reference=buggy_reference, patch=patch,
        preserve_test_files=test_files,
    )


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
