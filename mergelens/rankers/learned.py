"""Frozen project/time splits and logistic ranking from fixed-state signals."""

from collections.abc import Sequence, Set
from dataclasses import dataclass
from datetime import datetime
import math

from mergelens.bench.records import FeatureRow


@dataclass(frozen=True)
class StudyCase:
    case_id: str
    project: str
    revision: str
    timestamp: datetime
    data: str


@dataclass(frozen=True)
class StudyFold:
    project: str
    cutoff: datetime
    training: tuple[str, ...]
    evaluation: tuple[str, ...]


def freeze_folds(synthetic: Sequence[StudyCase], real: Sequence[StudyCase],
                 *, protected_revisions: Set[str]) -> tuple[StudyFold, ...]:
    if any(row.data != "SYNTHETIC" for row in synthetic) or any(row.data != "REAL DATA" for row in real):
        raise ValueError("Fold training requires synthetic cases and evaluation requires real cases")
    if len({row.case_id for row in (*synthetic, *real)}) != len(synthetic) + len(real):
        raise ValueError("Case IDs must be unique across training and evaluation")
    if any(row.timestamp.utcoffset() is None for row in (*synthetic, *real)):
        raise ValueError("Each case requires an absolute source commit timestamp")
    excluded = protected_revisions | {row.revision for row in real}
    folds = []
    for project in sorted({row.project for row in real}):
        evaluation = sorted((row for row in real if row.project == project), key=lambda row: row.case_id)
        cutoff = min(row.timestamp for row in evaluation)
        eligible = sorted(row.case_id for row in synthetic
                          if row.project != project and row.timestamp < cutoff and row.revision not in excluded)
        folds.append(StudyFold(project, cutoff, tuple(eligible), tuple(row.case_id for row in evaluation)))
    return tuple(folds)


FEATURE_NAMES = ("covered_changed_lines", "path_match", "import_match", "duration_s", "stored_failures")


@dataclass(frozen=True)
class FixedSignals:
    test_id: str
    values: tuple[int | float | bool, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.test_id, str) or not self.test_id:
            raise ValueError("A fixed feature row requires a test ID")
        if len(self.values) != len(FEATURE_NAMES) or any(
            type(value) not in (int, float, bool) or not math.isfinite(value) or value < 0 for value in self.values
        ):
            raise ValueError("Fixed ranking features must be five finite nonnegative signals")

    @classmethod
    def from_feature(cls, row: FeatureRow, *, duration_s: float, stored_failures: int = 0) -> "FixedSignals":
        if row.label is not None:
            raise ValueError("Ranking cannot accept labeled feature rows")
        return cls(row.test_id, (row.covered_changed_lines, row.path_match, row.import_match,
                                 duration_s, stored_failures))


@dataclass(frozen=True)
class LearnedOrder:
    test_id: str
    score: float
    reasons: tuple[tuple[str, float], ...]


class LogisticRanker:
    def __init__(self, signals: Sequence[FixedSignals], labels: Sequence[bool]):
        if len(signals) != len(labels) or set(labels) != {False, True}:
            raise ValueError("The training fold requires both classes with one label per test")
        from sklearn.linear_model import LogisticRegression
        from sklearn.preprocessing import StandardScaler

        self._scaler = StandardScaler()
        scaled = self._scaler.fit_transform([row.values for row in signals])
        self._model = LogisticRegression(class_weight="balanced", solver="lbfgs", random_state=417)
        self._model.fit(scaled, labels)

    def rank(self, tests: Sequence[FixedSignals]) -> tuple[LearnedOrder, ...]:
        if not tests:
            return ()
        if len({row.test_id for row in tests}) != len(tests):
            raise ValueError("A rank request must have a unique test ID per row")
        standardized = self._scaler.transform([row.values for row in tests])
        scores = self._model.predict_proba(standardized)[:, 1]
        orders = []
        for test, score, features in zip(tests, scores, standardized, strict=True):
            terms = [(name, float(value * coefficient)) for name, value, coefficient
                     in zip(FEATURE_NAMES, features, self._model.coef_[0], strict=True)]
            largest = sorted(terms, key=lambda term: (-abs(term[1]), term[0]))[:3]
            orders.append(LearnedOrder(test.test_id, float(score), tuple(largest)))
        return tuple(sorted(orders, key=lambda row: (-row.score, row.test_id)))
