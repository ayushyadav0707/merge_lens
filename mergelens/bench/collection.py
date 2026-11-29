"""Collect fixed test observations and coverage.py per-test contexts via the runner."""

import json
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from mergelens.runner import SandboxRunner, SandboxStatus


class CollectionError(RuntimeError):
    def __init__(self, reason: str, details: str):
        super().__init__(details)
        self.reason = reason


@dataclass(frozen=True)
class Observation:
    outcome: Literal["pass", "fail", "incomplete"]
    duration_s: float


@dataclass(frozen=True)
class FixedCollection:
    observations: dict[str, Observation]
    lines: dict[str, dict[str, frozenset[int]]]


def _read_json(path: Path) -> dict:
    try:
        contents = path.read_bytes()
    except OSError as error:
        raise CollectionError("suite unstable", f"missing or invalid result {path.name}: {error}") from error
    return _parse_json(contents, path.name)


def _parse_json(contents: bytes, filename: str) -> dict:
    try:
        payload = json.loads(contents.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise CollectionError("suite unstable", f"missing or invalid result {filename}: {error}") from error
    if not isinstance(payload, dict):
        raise CollectionError("suite unstable", f"expected an object in {filename}")
    return payload


def _observations(path: Path) -> dict[str, Observation]:
    payload = _read_json(path)
    ids = payload.get("collected")
    reports = payload.get("reports")
    if (
        not isinstance(ids, list) or any(not isinstance(item, str) or "::" not in item for item in ids)
        or len(set(ids)) != len(ids) or not isinstance(reports, dict) or set(reports) - set(ids)
    ):
        raise CollectionError("suite unstable", "invalid collected test IDs or phase reports")
    observations = {}
    for test in ids:
        entries = reports.get(test, [])
        phases, durations = {}, []
        if not isinstance(entries, list):
            raise CollectionError("suite unstable", f"invalid reports for {test}")
        for entry in entries:
            if not isinstance(entry, list) or len(entry) != 3:
                raise CollectionError("suite unstable", f"invalid report entry for {test}")
            stage, state, duration = entry
            if (
                stage not in ("setup", "call", "teardown") or stage in phases
                or state not in ("passed", "failed", "skipped")
                or type(duration) not in (int, float) or duration < 0 or not math.isfinite(duration)
            ):
                raise CollectionError("suite unstable", f"invalid phase or duration for {test}")
            phases[stage] = state
            durations.append(duration)
        if "failed" in phases.values():
            outcome = "fail"
        elif len(phases) == 3 and all(state == "passed" for state in phases.values()):
            outcome = "pass"
        else:
            outcome = "incomplete"
        observations[test] = Observation(outcome, math.fsum(durations))
    return observations


def _execution_ok(result, allowed: set[int]) -> None:
    if result.status is SandboxStatus.TIMEOUT:
        raise CollectionError("timeout", "sandbox command reached the wall-clock limit")
    if result.status is SandboxStatus.OUT_OF_MEMORY:
        raise CollectionError("suite unstable", "sandbox stopped at the 4 GiB memory limit")
    if result.returncode not in allowed:
        raise CollectionError("suite unstable", f"sandbox command exited {result.returncode}")


def collect_observations(
    runner: SandboxRunner,
    repository: Path,
    output: Path,
    *,
    tests: tuple[str, ...] | None = None,
    modules: tuple[str, ...] = (),
    coverage: bool = False,
) -> dict[str, Observation]:
    if modules and (tests is not None or len(set(modules)) != len(modules)):
        raise CollectionError("suite unstable", "Select unique suite modules or exact node IDs")
    for module in modules:
        if not re.fullmatch(r"(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.py", module):
            raise CollectionError("suite unstable", f"Invalid pytest module path: {module!r}")
    if tests == ():
        return {}
    artifacts = ["tests.json"]
    command = ["pytest", "-p", "no:cacheprovider", "-p", "mergelens_pytest", "--rootdir=/repo", "-q"]
    if coverage:
        artifacts.append(".coverage")
        command.extend(["--cov=.", "--cov-context=test", "--cov-report="])
    if modules:
        command.extend(["--", *modules])
    elif tests is not None:
        command.extend(["--", *tests])
    result = runner.run(command, repository, output, artifacts=artifacts)
    _execution_ok(result, {0, 1})
    observations = _observations(output / "tests.json")
    if not observations or (tests is not None and set(tests) != set(observations)):
        raise CollectionError("suite unstable", "pytest did not report the expected set of tests")
    if modules and {node.split("::", 1)[0] for node in observations} != set(modules):
        raise CollectionError("suite unstable", "pytest did not report the pinned suite modules")
    return observations


def read_coverage_contexts(path: Path, test_ids: Iterable[str]) -> dict[str, dict[str, frozenset[int]]]:
    """Read a saved coverage.py JSON export by pytest test ID."""
    return _coverage_contexts(_read_json(path), test_ids)


def parse_coverage_contexts(
    contents: bytes, test_ids: Iterable[str],
) -> dict[str, dict[str, frozenset[int]]]:
    """Parse the same coverage.py bytes that the stored-input reader verified."""
    return _coverage_contexts(_parse_json(contents, "coverage.json"), test_ids)


def _coverage_contexts(payload: dict, test_ids: Iterable[str]) -> dict[str, dict[str, frozenset[int]]]:
    files = payload.get("files")
    if not isinstance(files, dict):
        raise CollectionError("suite unstable", "invalid coverage file table")
    lines: dict[str, dict[str, set[int]]] = {test: {} for test in test_ids}
    for filename, data in files.items():
        relative = PurePosixPath(filename)
        if relative.is_absolute():
            if not relative.is_relative_to("/repo"):
                continue
            relative = relative.relative_to("/repo")
        if not relative.parts or ".." in relative.parts:
            raise CollectionError("suite unstable", f"invalid coverage file path {filename!r}")
        contexts = data.get("contexts") if isinstance(data, dict) else None
        if not isinstance(contexts, dict):
            raise CollectionError("suite unstable", f"missing coverage contexts for {filename}")
        for number, labels in contexts.items():
            if not number.isdecimal() or int(number) < 1 or not isinstance(labels, list):
                raise CollectionError("suite unstable", f"invalid line context for {filename}")
            for context in labels:
                if not isinstance(context, str):
                    raise CollectionError("suite unstable", f"invalid context name for {filename}")
                test, _, phase = context.rpartition("|")
                if test in lines and phase in {"setup", "run", "teardown"}:
                    lines[test].setdefault(relative.as_posix(), set()).add(int(number))
    return {test: {file: frozenset(numbers) for file, numbers in paths.items()} for test, paths in lines.items()}


def collect_fixed(
    runner: SandboxRunner, repository: Path, output: Path, *,
    include_paths: tuple[str, ...] = (), modules: tuple[str, ...] = (),
) -> FixedCollection:
    for name in include_paths:
        path = PurePosixPath(name)
        if not re.fullmatch(r"[A-Za-z0-9_./ -]+", name) or path.is_absolute() or ".." in path.parts:
            raise CollectionError("suite unstable", f"Invalid coverage export path: {name!r}")
    raw = output / "fixed-tests"
    observations = collect_observations(runner, repository, raw, coverage=True, modules=modules)
    if not (raw / ".coverage").is_file():
        raise CollectionError("suite unstable", "pytest-cov did not emit its coverage database")
    exported = output / "coverage"
    # The runner sets COVERAGE_FILE, which coverage.py 5.1 also honors.
    command = ["coverage", "json", "--show-contexts", "-o", "/scratch/coverage.json"]
    if include_paths:
        command.extend(("--include", ",".join(f"/repo/{name}" for name in include_paths)))
    result = runner.run(
        command,
        repository, exported, artifacts=["coverage.json"], inputs={".coverage": raw / ".coverage"},
    )
    _execution_ok(result, {0})
    return FixedCollection(observations, read_coverage_contexts(exported / "coverage.json", observations))
