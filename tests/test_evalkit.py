from fractions import Fraction
from math import sqrt
from statistics import NormalDist

import pytest

from mergelens.evalkit import (
    apfd, bootstrap_mean, mean_metrics, score_order, wilcoxon_paired,
)


def test_apfd_uses_first_positive_position_and_half_test_correction():
    assert apfd([False, True, False, True]) == pytest.approx(0.625)
    assert apfd([True]) == pytest.approx(0.5)
    assert apfd([False, False, False, True]) == pytest.approx(0.125)
    assert apfd([False]) is None


def test_provisional_metrics_on_hand_computed_case():
    order = ["first", "second", "third", "fourth"]
    labels = dict(zip(order, [False, True, False, True]))
    durations = dict(zip(order, [1, 2, 4, 1]))
    result = score_order(order, labels, durations, k=2, budget_s=3)
    assert result.apfd == pytest.approx(0.625)
    assert result.recall_at_k == 0.5
    assert result.recall_at_budget == 0.5
    assert result.time_to_first_s == 3
    assert result.missed_failure_rate == 0.5


def test_budget_counts_finishing_at_boundary_and_caps_k_to_suite_size():
    result = score_order(["a", "b"], {"a": False, "b": True}, {"a": 0.1, "b": 0.2},
                         k=10, budget_s=0.3)
    assert result.recall_at_budget == 1
    assert result.recall_at_k == 1
    assert result.missed_failure_rate == 0
    assert result.time_to_first_s == 0.3


def test_no_positives_is_undefined_and_order_must_be_complete():
    empty = score_order(["test"], {"test": False}, {"test": 2}, k=1, budget_s=1)
    assert all(getattr(empty, field) is None for field in (
        "apfd", "recall_at_k", "recall_at_budget", "time_to_first_s", "missed_failure_rate"
    ))
    with pytest.raises(ValueError, match="permutation"):
        score_order(["a", "b", "a"], {"a": True, "b": True}, {"a": 1, "b": 1}, k=1, budget_s=1)
    with pytest.raises(ValueError, match="duration"):
        score_order(["a"], {"a": True}, {"a": float("nan")}, k=1, budget_s=1)


def test_random_metric_average_across_saved_orderings():
    labels, durations = {"a": True, "b": False}, {"a": 1, "b": 2}
    summary = mean_metrics(
        score_order(order, labels, durations, k=1, budget_s=1)
        for order in (["a", "b"], ["b", "a"])
    )
    assert summary.apfd == 0.5
    assert summary.recall_at_k == 0.5
    assert summary.recall_at_budget == 0.5
    assert summary.time_to_first_s == 2
    assert summary.missed_failure_rate == 0.5


def test_bootstrap_means_resample_cases_with_fixed_seed():
    repeated = bootstrap_mean([4, 4, 4], seed=24)
    assert (repeated.mean, repeated.low, repeated.high, repeated.resamples) == (4, 4, 4, 10_000)
    two = bootstrap_mean([1, 3], seed=42)
    assert (two.mean, two.low, two.high) == (2, 1, 3)
    assert two == bootstrap_mean([1, 3], seed=42)


def test_bootstrap_interval_uses_percentiles_of_resampled_means():
    interval = bootstrap_mean([0, 0, 0, 8], seed=42)
    assert (interval.mean, interval.low, interval.high) == (2, 0, 6)


def test_paired_wilcoxon_preserves_mathematically_equal_apfd_differences():
    scores = [apfd([slot == first for slot in range(5)]) for first in range(5)]
    assert scores == [Fraction(9, 10), Fraction(7, 10), Fraction(1, 2), Fraction(3, 10), Fraction(1, 10)]
    result = wilcoxon_paired([scores[0]] * 7 + [scores[4]], [scores[1]] * 7 + [scores[3]])
    assert result.statistic == 4.5
    assert result.p_value == 0.0703125


def test_paired_wilcoxon_exact_distribution_zero_and_tied_differences():
    result = wilcoxon_paired([1, 2, 3], [0, 0, 0])
    assert (result.statistic, result.p_value, result.nonzero_pairs) == (0, 0.25, 3)
    tied = wilcoxon_paired([2, 1, 1], [1, 2, 1])
    assert (tied.statistic, tied.p_value, tied.nonzero_pairs) == (1.5, 1, 2)
    assert wilcoxon_paired([1], [1]).p_value == 1
    with pytest.raises(ValueError, match="paired"):
        wilcoxon_paired([1], [])


def test_recall_at_zero_counts_no_tests():
    result = score_order(["a", "b"], {"a": True, "b": False}, {"a": 1, "b": 1}, k=0, budget_s=2)
    assert result.recall_at_k == 0
    assert result.missed_failure_rate == 1
    assert result.recall_at_budget == 1


def test_bootstrap_lower_endpoint_uses_resampled_means():
    interval = bootstrap_mean([0, 8, 8, 8], seed=42)
    assert (interval.mean, interval.low, interval.high) == (6, 2, 8)


def test_paired_wilcoxon_uses_corrected_normal_approximation_above_fifty_pairs():
    result = wilcoxon_paired([1] * 40 + [-1] * 11, [0] * 51)

    # Each tied absolute difference has rank 26. The smaller rank sum is
    # 11 * 26, with a half-rank correction at the lower tail.
    reference = NormalDist(mu=51 * 13, sigma=13 * sqrt(51))
    assert (result.statistic, result.nonzero_pairs) == (286, 51)
    assert result.method == "normal approximation with continuity correction"
    assert result.p_value == pytest.approx(2 * reference.cdf(286.5))
