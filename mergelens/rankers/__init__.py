"""Deterministic baselines and the boundary before changed outcomes may be collected."""

import hashlib
import json
import os
import random
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol, TypeVar

from mergelens.analysis import Change
from mergelens.bench.records import FeatureRow, RankingResult
from mergelens.features import RankingTest, extract_feature

RANDOM_SHUFFLES = 1_000
_SETTINGS = ("A", "B")
_ARTIFACTS = ("rankings.jsonl", "random-orders.json", "features.jsonl")
RankedTest = tuple[str, float, tuple[str, ...]]


class Ranker(Protocol):
    name: str

    def fit(self, rows) -> None: ...
    def rank(self, change: Change, tests: Sequence[RankingTest]) -> list[RankedTest]: ...


class _Baseline:
    def fit(self, rows) -> None:
        """Heuristic baselines require no training."""


class RandomRanker(_Baseline):
    name = "random"

    def __init__(self, seed: int):
        self.seed = seed

    def shuffles(
        self, tests: Sequence[RankingTest], *, count: int = RANDOM_SHUFFLES,
    ) -> tuple[tuple[str, ...], ...]:
        ids = sorted(test.record.test_id for test in tests)
        rng = random.Random(self.seed)
        orders = []
        for _ in range(count):
            order = ids.copy()
            rng.shuffle(order)
            orders.append(tuple(order))
        return tuple(orders)

    def rank(self, change: Change, tests: Sequence[RankingTest]) -> list[RankedTest]:
        (order,) = self.shuffles(tests, count=1)
        return [
            (test_id, len(order) - rank, ("Fixed-seed random shuffle",))
            for rank, test_id in enumerate(order)
        ]


class ChangedFileRanker(_Baseline):
    name = "changed-file"

    def rank(self, change: Change, tests: Sequence[RankingTest]) -> list[RankedTest]:
        ranked = []
        for test in tests:
            feature = extract_feature(change, test, "B")
            reasons = []
            if feature.path_match:
                reasons.append("Test module name matches a changed source module")
            if feature.import_match:
                reasons.append("Static imports link this test to a changed file")
            ranked.append((feature.test_id, len(reasons), tuple(reasons or ["No path or import match"])))
        return sorted(ranked, key=lambda entry: (-entry[1], entry[0]))


class CoverageRanker(_Baseline):
    name = "coverage-based"

    def rank(self, change: Change, tests: Sequence[RankingTest]) -> list[RankedTest]:
        times = {test.record.test_id: test.record.duration_s for test in tests}
        ranked = []
        for test in tests:
            feature = extract_feature(change, test, "B")
            score = feature.covered_changed_lines
            ranked.append((feature.test_id, score, (f"Fixed run covered {score} changed line(s)",)))
        return sorted(ranked, key=lambda entry: (-entry[1], times[entry[0]], entry[0]))


@dataclass(frozen=True)
class RankingReceipt:
    files: tuple[tuple[Path, str], ...]
    rankings: dict[str, tuple[RankingResult, ...]]
    random_orders: dict[str, tuple[tuple[str, ...], ...]]


def _digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _persist(path: Path, rows, *, jsonl: bool = False) -> tuple[Path, str]:
    with path.open("x", encoding="utf-8") as stream:
        if jsonl:
            for row in rows:
                stream.write(json.dumps(asdict(row), allow_nan=False) + "\n")
        else:
            json.dump(rows, stream, allow_nan=False, separators=(",", ":"))
            stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return path, _digest(path)


def save_rankings(
    output: Path,
    run_id: str,
    case_id: str,
    change: Change,
    sets: Mapping[str, Sequence[RankingTest]],
    *,
    seed: int,
    test_id_ties: bool = False,
) -> RankingReceipt:
    if set(sets) != set(_SETTINGS):
        raise ValueError("both Settings A and B must be ranked before labelling")
    output = output.resolve()
    files, results, samples = [], {}, {}
    for setting in _SETTINGS:
        tests = sets[setting]
        setting_seed = int.from_bytes(
            hashlib.sha256(f"{seed}\0{case_id}\0{setting}".encode()).digest(), byteorder="big",
        )
        random_ranker = RandomRanker(setting_seed)
        slots = output / setting
        slots.mkdir(parents=True)
        rows = []
        for ranker in (random_ranker, ChangedFileRanker(), CoverageRanker()):
            order = ranker.rank(change, tests)
            if test_id_ties and ranker.name == CoverageRanker.name:
                order.sort(key=lambda row: (-row[1], row[0]))
            rows.append(RankingResult(
                run_id, case_id, ranker.name, tuple(row[0] for row in order),
                tuple(row[1] for row in order), tuple(row[2] for row in order),
            ))
        samples[setting] = random_ranker.shuffles(tests)
        results[setting] = tuple(rows)
        files.append(_persist(slots / "rankings.jsonl", rows, jsonl=True))
        files.append(_persist(slots / "random-orders.json", samples[setting]))
        features = [extract_feature(change, test, setting) for test in tests]
        files.append(_persist(slots / "features.jsonl", features, jsonl=True))
    return RankingReceipt(tuple(files), results, samples)


Outcome = TypeVar("Outcome")


def _saved_rankings_match(receipt: RankingReceipt, output: Path, run_id: str, case_id: str) -> bool:
    expected = tuple(output / setting / name for setting in _SETTINGS for name in _ARTIFACTS)
    if tuple(path for path, _ in receipt.files) != expected:
        return False
    if set(receipt.rankings) != set(_SETTINGS) or set(receipt.random_orders) != set(_SETTINGS):
        return False
    for path, digest in receipt.files:
        if path.is_symlink() or not path.is_file() or _digest(path) != digest:
            return False

    for setting in _SETTINGS:
        rankings_file, orders_file, features_file = (output / setting / name for name in _ARTIFACTS)
        with rankings_file.open(encoding="utf-8") as stream:
            rankings = tuple(RankingResult(**json.loads(line)) for line in stream)
        with features_file.open(encoding="utf-8") as stream:
            features = tuple(FeatureRow(**json.loads(line)) for line in stream)
        test_ids = {row.test_id for row in features}
        if len(test_ids) != len(features) or any(
            row.case_id != case_id or row.setting != setting or row.label is not None for row in features
        ):
            return False
        if (
            rankings != receipt.rankings[setting]
            or tuple(row.ranker for row in rankings)
            != (RandomRanker.name, ChangedFileRanker.name, CoverageRanker.name)
            or any(row.run_id != run_id or row.case_id != case_id or set(row.ordered_test_ids) != test_ids
                   for row in rankings)
        ):
            return False

        orders = tuple(tuple(order) for order in json.loads(orders_file.read_text(encoding="utf-8")))
        if (
            orders != receipt.random_orders[setting] or len(orders) != RANDOM_SHUFFLES
            or orders[0] != rankings[0].ordered_test_ids
            or any(len(order) != len(test_ids) or set(order) != test_ids for order in orders)
        ):
            return False
    return True


def reveal_after_rank(
    receipt: RankingReceipt, *, output: Path, run_id: str, case_id: str, collect: Callable[[], Outcome],
) -> Outcome:
    try:
        ready = _saved_rankings_match(receipt, output.resolve(), run_id, case_id)
    except (OSError, TypeError, ValueError, KeyError):
        ready = False
    if not ready:
        raise RuntimeError("rankings for this run and case must be saved and intact before changed outcomes")
    return collect()
