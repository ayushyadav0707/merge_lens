from pathlib import Path

import pytest

from mergelens.bench.collection import CollectionError, Observation
from mergelens.bench.labelling import calibrate, classify, label_reversed, stage_label_checkout


OLD = "test_seed.py::test_seed"
NEW = "test_new.py::test_new"
FLAKY = "test_seed.py::test_flaky"
FAILING = "test_seed.py::test_bad"
SKIP = "test_seed.py::test_skip"


def fixture_states(tmp_path):
    fixed, buggy = tmp_path / "fixed", tmp_path / "buggy"
    fixed.mkdir()
    buggy.mkdir()
    for state in (fixed, buggy):
        (state / "test_seed.py").write_text("same test")
    (fixed / "test_new.py").write_text("new test")
    (buggy / "code.py").write_text("buggy source")
    return fixed, buggy


def test_three_runs_and_both_settings(tmp_path):
    fixed, buggy = fixture_states(tmp_path)
    passed = Observation("pass", 0.4)
    failed = Observation("fail", 0.1)
    skipped = Observation("incomplete", 0.1)
    runs = [
        {OLD: passed, NEW: passed, FLAKY: passed, FAILING: failed, SKIP: skipped},
        {OLD: passed, NEW: passed, FLAKY: failed, FAILING: failed, SKIP: skipped},
        {OLD: passed, NEW: passed, FAILING: failed, SKIP: skipped},
    ]
    baseline = classify("toy/01", runs, fixed, buggy)
    assert baseline.stable == (NEW, OLD)
    assert baseline.flaky == (FLAKY,)
    assert baseline.baseline_failing == (FAILING, SKIP)
    assert baseline.settings == {"A": (OLD,), "B": (NEW, OLD)}
    assert label_reversed(baseline, {OLD: passed, NEW: failed}) == {
        "A": {OLD: False}, "B": {OLD: False, NEW: True},
    }
    with pytest.raises(CollectionError, match="incomplete"):
        label_reversed(baseline, {OLD: passed, NEW: skipped})
    with pytest.raises(ValueError, match="exactly three"):
        classify("toy/01", runs[:2], fixed, buggy)


def test_stages_fixed_tests_over_buggy_source_without_mutating_snapshots(tmp_path):
    fixed, buggy = fixture_states(tmp_path)
    destination = tmp_path / "label"
    stage_label_checkout(fixed, buggy, destination, (NEW, OLD))
    assert (destination / "code.py").read_text() == "buggy source"
    assert (destination / "test_new.py").read_text() == "new test"
    assert not (buggy / "test_new.py").exists()


def test_fixed_collect_durations_update_records_and_check_stability(tmp_path):
    fixed, buggy = fixture_states(tmp_path)
    baseline = classify("toy/01", [{OLD: Observation("pass", 1)}] * 3, fixed, buggy)
    [record] = calibrate(baseline, {OLD: Observation("pass", 0.2)})
    assert record.duration_s == 0.2
    with pytest.raises(CollectionError, match="fixed"):
        calibrate(baseline, {OLD: Observation("fail", 0.2)})


def test_changed_fixed_test_data_limits_only_its_consumers_to_setting_b(tmp_path):
    fixed, buggy = fixture_states(tmp_path)
    other = "test_seed.py::test_other"
    passed, failed = Observation("pass", 0.2), Observation("fail", 0.2)
    runs = [{OLD: passed, other: passed}] * 3
    baseline = classify("toy/01", runs, fixed, buggy, fixed_only_tests=frozenset({OLD}))
    assert baseline.settings == {"A": (other,), "B": (other, OLD)}
    assert label_reversed(baseline, {OLD: failed, other: passed}) == {
        "A": {other: False}, "B": {other: False, OLD: True},
    }
