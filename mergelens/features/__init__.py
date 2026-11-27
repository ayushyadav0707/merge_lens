"""Compute fixed-state features from test metadata, coverage and source changes."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from mergelens.analysis import Change
from mergelens.bench.records import FeatureRow, TestRecord


@dataclass(frozen=True)
class RankingTest:
    record: TestRecord
    coverage: Mapping[str, frozenset[int]]


def _imports_changed(test_file: str, change: Change) -> bool:
    pending = [test_file]
    visited = {test_file}
    while pending:
        dependencies = change.imports.get(pending.pop(), frozenset())
        if dependencies.intersection(change.lines):
            return True
        pending.extend(dependencies - visited)
        visited.update(dependencies)
    return False


def extract_feature(change: Change, test: RankingTest, setting: str) -> FeatureRow:
    record = test.record
    stem = PurePosixPath(record.file).stem
    path_match = record.file in change.lines or any(
        stem in {f"test_{PurePosixPath(file).stem}", f"{PurePosixPath(file).stem}_test"}
        for file in change.lines if PurePosixPath(file).suffix == ".py"
    )
    covered = sum(len(lines.intersection(test.coverage.get(file, ()))) for file, lines in change.lines.items())
    return FeatureRow(record.case_id, setting, record.test_id, path_match,
                      _imports_changed(record.file, change), covered, None)
