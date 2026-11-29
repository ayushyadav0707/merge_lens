"""Score saved rankings and compare methods across cases."""

import math
import random
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, fields
from decimal import Decimal
from fractions import Fraction
from statistics import fmean


@dataclass(frozen=True)
class Metrics:
    apfd: Fraction | None
    recall_at_k: float | None
    recall_at_budget: float | None
    time_to_first_s: float | None
    missed_failure_rate: float | None


def apfd(ordered_labels: Sequence[bool]) -> Fraction | None:
    """Compute exact single-fault APFD to preserve ties in paired comparisons."""
    n = len(ordered_labels)
    first = next((position for position, positive in enumerate(ordered_labels, 1) if positive), None)
    if first is None:
        return None
    return 1 - Fraction(first, n) + Fraction(1, 2 * n)


def _finite_nonnegative(value: object, field: str) -> None:
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{field} must be finite and nonnegative")


def score_order(
    order: Sequence[str],
    labels: Mapping[str, bool],
    durations: Mapping[str, float],
    *,
    k: int,
    budget_s: float | Decimal,
) -> Metrics:
    if len(order) != len(labels) or set(order) != set(labels) or set(durations) != set(labels):
        raise ValueError("order must be a permutation of the labelled tests with available durations")
    if type(k) is not int or k < 0:
        raise ValueError("k must be a nonnegative integer")
    if isinstance(budget_s, Decimal):
        if not budget_s.is_finite() or budget_s < 0:
            raise ValueError("budget must be finite and nonnegative")
    else:
        _finite_nonnegative(budget_s, "budget")
    if any(type(label) is not bool for label in labels.values()):
        raise ValueError("labels must be booleans")
    for duration in durations.values():
        _finite_nonnegative(duration, "duration")
    ordered = [labels[test] for test in order]
    positives = sum(ordered)
    if positives == 0:
        return Metrics(None, None, None, None, None)

    # PROVISIONAL Recall@K is positives among the first K tests divided by all positives.
    recall_at_k = sum(ordered[:k]) / positives
    elapsed = Decimal(0)
    budget = Decimal(str(budget_s))
    first = None
    within_budget = 0
    for test in order:
        elapsed += Decimal(str(durations[test]))
        if labels[test]:
            # PROVISIONAL time to first failure includes the first positive test's duration.
            if first is None:
                first = float(elapsed)
            # PROVISIONAL recall at time budget counts positives that finish by the budget.
            within_budget += elapsed <= budget
    # PROVISIONAL missed-failure rate is one minus Recall@K.
    return Metrics(apfd(ordered), recall_at_k, within_budget / positives, first, 1 - recall_at_k)


def mean_metrics(scores: Iterable[Metrics]) -> Metrics:
    observations = tuple(scores)
    means = {}
    for field in fields(Metrics):
        if field.name == "apfd":
            continue
        defined = [value for score in observations if (value := getattr(score, field.name)) is not None]
        means[field.name] = fmean(defined) if defined else None
    apfd_values = [score.apfd for score in observations if score.apfd is not None]
    apfd_mean = sum(apfd_values, Fraction()) / len(apfd_values) if apfd_values else None
    return Metrics(apfd=apfd_mean, **means)


@dataclass(frozen=True)
class ConfidenceInterval:
    mean: float
    low: float
    high: float
    cases: int
    resamples: int


def _percentile(sorted_values: Sequence[float], proportion: float) -> float:
    offset = proportion * (len(sorted_values) - 1)
    lower = math.floor(offset)
    upper = math.ceil(offset)
    return sorted_values[lower] + (offset - lower) * (sorted_values[upper] - sorted_values[lower])


def bootstrap_mean(
    case_values: Sequence[float], *, seed: int, resamples: int = 10_000,
) -> ConfidenceInterval:
    """Return a 95% percentile interval from independent case-level resamples."""
    if not case_values or any(not math.isfinite(value) for value in case_values):
        raise ValueError("bootstrap requires finite case-level values")
    if type(resamples) is not int or resamples <= 0:
        raise ValueError("resamples must be a positive integer")
    rng = random.Random(seed)
    count = len(case_values)
    means = sorted(fmean(rng.choices(case_values, k=count)) for _ in range(resamples))
    return ConfidenceInterval(fmean(case_values), _percentile(means, 0.025),
                              _percentile(means, 0.975), count, resamples)


@dataclass(frozen=True)
class WilcoxonResult:
    statistic: float
    p_value: float
    nonzero_pairs: int
    method: str


def wilcoxon_paired(left: Sequence[float | Fraction], right: Sequence[float | Fraction]) -> WilcoxonResult:
    """Use midranks, drop zero differences, and preserve exact paired inputs."""
    if not left or len(left) != len(right):
        raise ValueError("Wilcoxon requires nonempty paired samples of equal size")
    differences = [x - y for x, y in zip(left, right, strict=True)]
    if any(not math.isfinite(difference) for difference in differences):
        raise ValueError("Wilcoxon requires finite paired differences")
    sorted_pairs = sorted((abs(diff), diff > 0) for diff in differences if diff)
    size = len(sorted_pairs)
    if not size:
        return WilcoxonResult(0, 1, 0, "all differences zero")

    # Store twice each midrank so the exact sign distribution has integer indices.
    ranks, positive_rank = [], 0
    first = 0
    while first < size:
        last = first + 1
        while last < size and sorted_pairs[last][0] == sorted_pairs[first][0]:
            last += 1
        twice_midrank = first + 1 + last
        ranks.extend([twice_midrank] * (last - first))
        positive_rank += twice_midrank * sum(sign for _, sign in sorted_pairs[first:last])
        first = last
    total = sum(ranks)
    statistic = min(positive_rank, total - positive_rank)
    if size <= 50:
        ways = [1] + [0] * total
        reached = 0
        for rank in ranks:
            for score in range(reached, -1, -1):
                ways[score + rank] += ways[score]
            reached += rank
        p_value = min(1.0, 2 * sum(ways[:statistic + 1]) / (2 ** size))
        method = "exact conditional signs"
    else:
        deviation = max(0, total / 2 - statistic - 1)
        sd = math.sqrt(sum(rank ** 2 for rank in ranks) / 4)
        p_value = math.erfc(deviation / (sd * math.sqrt(2)))
        method = "normal approximation with continuity correction"
    return WilcoxonResult(statistic / 2, p_value, size, method)
