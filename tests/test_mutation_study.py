from datetime import datetime, timezone

import pytest

from mergelens.bench.records import FeatureRow
from mergelens.mutation import select_branch_mutants
from mergelens.rankers.learned import FixedSignals, StudyCase, freeze_folds


def test_branch_mutants_balance_modules_and_deduplicate_lines():
    source = b"def odd(value):\n    return 1 if value else (2 if value < 0 else 3)\n"
    other = b"def value(flag):\n    if flag:\n        return 1\n    return 0\n"
    sources = {"first.py": source, "other.py": other}
    coverage = {"first.py": frozenset({2}), "other.py": frozenset({2})}
    selected = select_branch_mutants(sources, coverage, seed=417, limit=10)
    assert {(row.module, row.line) for row in selected} == {("first.py", 2), ("other.py", 2)}
    assert all(b"not (" in row.content and row.data == "SYNTHETIC" for row in selected)
    assert selected == select_branch_mutants(dict(reversed(tuple(sources.items()))), coverage, seed=417, limit=10)


def test_freeze_folds_excludes_project_future_and_real_revisions():
    def case(case_id, project, day, data, revision):
        return StudyCase(case_id, project, revision * 40, datetime(2016, 6, day, tzinfo=timezone.utc), data)

    training = [
        case("old-other", "pandas", 1, "SYNTHETIC", "a"),
        case("same-project", "black", 1, "SYNTHETIC", "b"),
        case("future", "pandas", 4, "SYNTHETIC", "c"),
        case("reuse", "pandas", 1, "SYNTHETIC", "d"),
    ]
    evaluation = [case("held-out", "black", 3, "REAL DATA", "e")]
    [fold] = freeze_folds(training, evaluation, protected_revisions={"d" * 40})
    assert fold.project == "black"
    assert fold.training == ("old-other",)
    assert fold.evaluation == ("held-out",)


def test_learned_ranker_inputs_reject_labeled_feature_rows():
    feature = FeatureRow("held-out", "B", "test.py::test_one", True, False, 4, True)
    with pytest.raises(ValueError, match="labeled"):
        FixedSignals.from_feature(feature, duration_s=1)
