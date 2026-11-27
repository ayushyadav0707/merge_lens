"""Strict append-only JSONL records for analysis and evaluation artifacts."""

import json
import math
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, fields
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from types import MappingProxyType
from typing import BinaryIO, TypeVar


def _text(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")


def _flag(value: object, name: str) -> None:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")


def _number(value: object, name: str, *, minimum: float | None = None) -> None:
    try:
        valid = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid or (minimum is not None and value < minimum):
        raise ValueError(f"{name} must be a finite number in range")


def _tuple(value: object, name: str) -> tuple:
    if type(value) not in (list, tuple):
        raise ValueError(f"{name} must be an array")
    return tuple(value)


@dataclass(frozen=True)
class TestRecord:
    case_id: str
    test_id: str
    file: str
    duration_s: float
    stable: bool
    preexisting: bool
    flaky: bool

    def __post_init__(self) -> None:
        for name in ("case_id", "test_id", "file"):
            _text(getattr(self, name), name)
        _number(self.duration_s, "duration_s", minimum=0)
        for name in ("stable", "preexisting", "flaky"):
            _flag(getattr(self, name), name)
        if self.stable and self.flaky:
            raise ValueError("a stable test cannot be flaky")


@dataclass(frozen=True)
class FeatureRow:
    case_id: str
    setting: str
    test_id: str
    path_match: bool
    import_match: bool
    covered_changed_lines: int
    label: bool | None

    def __post_init__(self) -> None:
        _text(self.case_id, "case_id")
        _text(self.test_id, "test_id")
        if self.setting not in ("A", "B", "M"):
            raise ValueError("setting must be A, B or M")
        _flag(self.path_match, "path_match")
        _flag(self.import_match, "import_match")
        if type(self.covered_changed_lines) is not int or self.covered_changed_lines < 0:
            raise ValueError("covered_changed_lines must be a nonnegative integer")
        if self.label is not None:
            _flag(self.label, "label")


@dataclass(frozen=True)
class RankingResult:
    run_id: str
    case_id: str
    ranker: str
    ordered_test_ids: tuple[str, ...]
    scores: tuple[float, ...]
    reasons: tuple[tuple[str, ...], ...]

    def __post_init__(self) -> None:
        for name in ("run_id", "case_id", "ranker"):
            _text(getattr(self, name), name)
        ids = _tuple(self.ordered_test_ids, "ordered_test_ids")
        scores = _tuple(self.scores, "scores")
        reasons = tuple(_tuple(row, "reason list") for row in _tuple(self.reasons, "reasons"))
        if not len(ids) == len(scores) == len(reasons):
            raise ValueError("ranking arrays must have the same length")
        for test_id, score, row in zip(ids, scores, reasons, strict=True):
            _text(test_id, "test_id")
            _number(score, "score")
            if not row:
                raise ValueError("each ranked test needs a reason")
            for reason in row:
                _text(reason, "reason")
        if len(ids) != len(set(ids)):
            raise ValueError("ordered_test_ids contains duplicates")
        object.__setattr__(self, "ordered_test_ids", ids)
        object.__setattr__(self, "scores", scores)
        object.__setattr__(self, "reasons", reasons)


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    git_commit: str
    plan_hash: str | None
    seeds: Mapping[str, int]
    start_time: str
    end_time: str

    def __post_init__(self) -> None:
        _text(self.run_id, "run_id")
        if not isinstance(self.git_commit, str) or not re.fullmatch(
            r"[0-9a-f]{40}|[0-9a-f]{64}", self.git_commit
        ):
            raise ValueError("git_commit must be a full Git object ID")
        if self.plan_hash is not None and (
            not isinstance(self.plan_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", self.plan_hash)
        ):
            raise ValueError("plan_hash must be a SHA-256 hash or null")
        if not isinstance(self.seeds, Mapping) or not self.seeds:
            raise ValueError("seeds must be a nonempty object")
        for name, seed in self.seeds.items():
            _text(name, "seed name")
            if type(seed) is not int or seed < 0:
                raise ValueError("seeds must contain nonnegative integers")
        object.__setattr__(self, "seeds", MappingProxyType(dict(self.seeds)))
        start = self._time(self.start_time, "start_time")
        end = self._time(self.end_time, "end_time")
        if end < start:
            raise ValueError("end_time must not precede start_time")

    @staticmethod
    def _time(value: str, name: str) -> datetime:
        _text(value, name)
        try:
            result = datetime.fromisoformat(value)
        except ValueError as error:
            raise ValueError(f"{name} must be a UTC ISO 8601 timestamp") from error
        if result.utcoffset() != timedelta():
            raise ValueError(f"{name} must be a UTC timestamp")
        return result


Record = TypeVar("Record", TestRecord, FeatureRow, RankingResult, RunRecord)
_KEYS = {
    TestRecord: ("case_id", "test_id"),
    FeatureRow: ("case_id", "setting", "test_id"),
    RankingResult: ("run_id", "case_id", "ranker"),
    RunRecord: ("run_id",),
}


def _identity(record: Record) -> tuple[str, ...]:
    return tuple(getattr(record, name) for name in _KEYS[type(record)])


def unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON object key")
    return result


def _records(file: BinaryIO, record_type: type[Record]) -> Iterator[Record]:
    seen = set()
    for line_number, line in enumerate(file, 1):
        try:
            value = json.loads(line.decode("utf-8"), object_pairs_hook=unique_json_object)
            if not isinstance(value, dict):
                raise ValueError("expected a JSON object")
            record = record_type(**value)
            identity = _identity(record)
            if identity in seen:
                raise ValueError(f"duplicate record key: {identity!r}")
            seen.add(identity)
        except (TypeError, ValueError, RecursionError) as error:
            raise ValueError(f"line {line_number}: {error}") from error
        yield record


def read_records(path: Path, record_type: type[Record]) -> list[Record]:
    from fcntl import LOCK_SH, flock

    if record_type not in _KEYS:
        raise TypeError("unsupported record type")
    with path.open("rb") as file:
        flock(file.fileno(), LOCK_SH)
        return list(_records(file, record_type))


def parse_record_snapshot(contents: bytes, record_type: type[Record]) -> list[Record]:
    """Parse a completed JSONL artifact from its verified bytes."""
    if record_type not in _KEYS:
        raise TypeError("unsupported record type")
    return list(_records(BytesIO(contents), record_type))


def _record_line(record: Record) -> bytes:
    if type(record) not in _KEYS:
        raise TypeError("unsupported record type")
    value = {}
    for field in fields(record):
        item = getattr(record, field.name)
        value[field.name] = dict(item) if isinstance(item, Mapping) else item
    return (json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def encode_record_snapshot(records: Iterable[Record]) -> bytes:
    """Encode records for a new JSONL artifact with a single writer."""
    seen = set()
    lines = []
    for record in records:
        line = _record_line(record)
        identity = _identity(record)
        if identity in seen:
            raise ValueError(f"duplicate record key: {identity!r}")
        seen.add(identity)
        lines.append(line)
    return b"".join(lines)


def append_record(path: Path, record: Record) -> None:
    from fcntl import LOCK_EX, flock

    line = _record_line(record)
    with path.open("a+b") as file:
        flock(file.fileno(), LOCK_EX)
        file.seek(0)
        for existing in _records(file, type(record)):
            if _identity(existing) == _identity(record):
                raise ValueError(f"duplicate record key: {_identity(record)!r}")
        if file.tell():
            file.seek(-1, 2)
            if file.read(1) != b"\n":
                line = b"\n" + line
        file.write(line)
