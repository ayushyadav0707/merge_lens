"""Classify three fixed runs and label stable tests on the reversed source."""

import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from statistics import median

from mergelens.bench.collection import CollectionError, Observation
from mergelens.bench.records import TestRecord


@dataclass(frozen=True)
class Baseline:
    records: tuple[TestRecord, ...]
    stable: tuple[str, ...]
    flaky: tuple[str, ...]
    baseline_failing: tuple[str, ...]

    @property
    def settings(self) -> dict[str, tuple[str, ...]]:
        return {
            "A": tuple(record.test_id for record in self.records if record.stable and record.preexisting),
            "B": self.stable,
        }


def _test_file(test_id: str) -> str:
    filename, sep, _ = test_id.partition("::")
    path = PurePosixPath(filename)
    if not sep or not path.parts or path.is_absolute() or ".." in path.parts or "\\" in filename:
        raise ValueError(f"invalid toy test ID {test_id!r}")
    return path.as_posix()


def classify(
    case_id: str,
    runs: Sequence[Mapping[str, Observation]],
    fixed: Path,
    buggy: Path,
    *,
    fixed_only_tests: frozenset[str] = frozenset(),
) -> Baseline:
    if len(runs) != 3:
        raise ValueError("baseline classification requires exactly three fixed runs")
    all_tests = sorted(set().union(*(run.keys() for run in runs)))
    records, stable, flaky, failing = [], [], [], []
    unchanged = {}
    for test in all_tests:
        filename = _test_file(test)
        if filename not in unchanged:
            previous, current = buggy / filename, fixed / filename
            unchanged[filename] = previous.is_file() and current.read_bytes() == previous.read_bytes()
        results = [run.get(test) for run in runs]
        outcomes = {result.outcome if result else "missing" for result in results}
        is_stable = outcomes == {"pass"}
        is_flaky = len(outcomes) > 1
        group = stable if is_stable else flaky if is_flaky else failing
        group.append(test)
        records.append(TestRecord(
            case_id, test, filename,
            median(result.duration_s for result in results if result is not None),
            is_stable, unchanged[filename] and test not in fixed_only_tests, is_flaky,
        ))
    return Baseline(tuple(records), tuple(stable), tuple(flaky), tuple(failing))


def calibrate(baseline: Baseline, fixed: Mapping[str, Observation]) -> tuple[TestRecord, ...]:
    if any(test not in fixed or fixed[test].outcome != "pass" for test in baseline.stable):
        raise CollectionError("suite unstable", "a stable baseline test did not pass in fixed coverage collection")
    return tuple(
        replace(record, duration_s=fixed[record.test_id].duration_s) if record.stable else record
        for record in baseline.records
    )


def stage_label_checkout(fixed: Path, buggy: Path, destination: Path, stable: Sequence[str]) -> None:
    """Put fixed test modules alongside the reversed source for Setting B."""
    if destination.exists():
        raise FileExistsError(destination)
    if any(destination.resolve().is_relative_to(tree.resolve()) for tree in (fixed, buggy)):
        raise ValueError("label checkout must be separate from fixed and reversed snapshots")
    shutil.copytree(buggy, destination, symlinks=True)
    for filename in sorted({_test_file(test) for test in stable}):
        target = destination / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fixed / filename, target)


def label_reversed(
    baseline: Baseline,
    observations: Mapping[str, Observation],
) -> dict[str, dict[str, bool]]:
    if set(observations) != set(baseline.stable):
        raise CollectionError("suite unstable", "changed test IDs differ from the stable baseline")
    if any(observations[test].outcome not in ("pass", "fail") for test in baseline.stable):
        raise CollectionError("suite unstable", "a stable test produced an incomplete changed outcome")
    return {
        setting: {test: observations[test].outcome == "fail" for test in tests}
        for setting, tests in baseline.settings.items()
    }
