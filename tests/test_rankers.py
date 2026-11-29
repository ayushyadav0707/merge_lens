import builtins
import io
from dataclasses import replace
from pathlib import Path

import pytest

from mergelens.analysis import Change
from mergelens.bench.records import TestRecord as Record
from mergelens.features import RankingTest
from mergelens.rankers import (
    ChangedFileRanker, CoverageRanker, RandomRanker, reveal_after_rank, save_rankings,
)


def test_coverage_ties_break_by_duration_then_identifier():
    change = Change({"math_ops.py": frozenset({2, 3})}, {}, {})
    tests = tuple(
        RankingTest(Record("case", f"test_ops.py::{name}", "test_ops.py", duration, True, True, False),
                    {"math_ops.py": frozenset(covered)})
        for name, duration, covered in (
            ("test_b", 2, {2, 3}), ("test_a", 2, {2, 3}), ("test_z", 1, {2, 3}),
            ("test_w", 0.1, {2}), ("test_c", 0.01, {4}),
        )
    )
    ranked = CoverageRanker().rank(change, tests)
    assert [item[0].split("::")[1] for item in ranked] == [
        "test_z", "test_a", "test_b", "test_w", "test_c",
    ]
    assert [item[1] for item in ranked] == [2, 2, 2, 1, 0]
    assert all(item[2] for item in ranked)


def test_frozen_rankings_break_equal_coverage_by_identifier(tmp_path):
    tests = tuple(
        RankingTest(Record("case", f"test.py::{name}", "test.py", duration, True, True, False), {})
        for name, duration in (("z", 0.01), ("a", 1))
    )
    receipt = save_rankings(
        tmp_path, "run", "case", Change({}, {}, {}), {"A": tests, "B": tests},
        seed=7, test_id_ties=True,
    )
    for setting in ("A", "B"):
        assert receipt.rankings[setting][2].ordered_test_ids == ("test.py::a", "test.py::z")


def test_changed_file_uses_path_and_transitive_imports():
    change = Change({"ops.py": frozenset({1})}, {}, {
        "test_ops.py": frozenset({"ops.py"}),
        "test_wrapper.py": frozenset({"wrapper.py"}),
        "wrapper.py": frozenset({"ops.py", "test_wrapper.py"}),
    })
    tests = tuple(
        RankingTest(Record("case", f"{file}::test", file, 1, True, True, False), {})
        for file in ("test_other.py", "test_wrapper.py", "test_ops.py")
    )
    result = ChangedFileRanker().rank(change, tests)
    assert [(test, score) for test, score, _ in result] == [
        ("test_ops.py::test", 2), ("test_wrapper.py::test", 1), ("test_other.py::test", 0),
    ]


def test_changed_file_ties_break_by_identifier():
    change = Change({}, {}, {})
    tests = [
        RankingTest(Record("case", f"test.py::{name}", "test.py", duration, True, True, False), {})
        for name, duration in (("z", 0.01), ("a", 1))
    ]
    assert [test_id for test_id, _, _ in ChangedFileRanker().rank(change, tests)] == ["test.py::a", "test.py::z"]


def test_random_samples_are_seeded_permutations_independent_of_input_order():
    tests = tuple(
        RankingTest(Record("case", f"test.py::{i}", "test.py", 1, True, True, False), {})
        for i in range(5)
    )
    orders = RandomRanker(11).shuffles(tests)
    assert len(orders) == 1_000
    assert all(set(order) == {item.record.test_id for item in tests} for order in orders)
    assert len(set(orders)) == 120
    assert orders == RandomRanker(11).shuffles(tuple(reversed(tests)))
    assert orders != RandomRanker(12).shuffles(tests)


def test_leakage_guard_blocks_changed_outcomes_when_ranking_file_missing(tmp_path):
    case = "case"
    test = RankingTest(Record(case, "test.py::test", "test.py", 1, True, True, False), {})
    change = Change({}, {}, {})
    receipt = save_rankings(tmp_path, "run", case, change, {"A": (), "B": (test,)}, seed=7)
    assert {key for key in receipt.rankings} == {"A", "B"}
    assert all(path.is_file() for path, _ in receipt.files)
    assert reveal_after_rank(receipt, output=tmp_path, run_id="run", case_id=case,
                             collect=lambda: "label call") == "label call"
    receipt.files[-1][0].unlink()
    with pytest.raises(RuntimeError, match="saved"):
        reveal_after_rank(receipt, output=tmp_path, run_id="run", case_id=case,
                          collect=lambda: pytest.fail("changed outcomes were read before ranking"))


def test_leakage_guard_detects_modified_saved_file(tmp_path):
    receipt = save_rankings(tmp_path, "run", "case", Change({}, {}, {}), {"A": (), "B": ()}, seed=7)
    orders = tmp_path / "B" / "random-orders.json"
    original = orders.read_bytes()
    orders.write_bytes(b" " + original)
    with pytest.raises(RuntimeError, match="saved"):
        reveal_after_rank(receipt, output=tmp_path, run_id="run", case_id="case",
                          collect=lambda: pytest.fail("changed outcomes were read after a receipt file changed"))


@pytest.mark.parametrize("alias", ["symlink", "parent-segment"])
def test_leakage_guard_accepts_same_output_through_aliased_parent(tmp_path, alias):
    real = tmp_path / "real"
    real.mkdir()
    nested = real / "nested"
    nested.mkdir()
    if alias == "symlink":
        parent = tmp_path / "alias"
        try:
            parent.symlink_to(real, target_is_directory=True)
        except (NotImplementedError, PermissionError):
            pytest.skip("directory symlinks unavailable")
    else:
        parent = nested / ".."
    output = parent / "ordering"
    receipt = save_rankings(output, "run", "case", Change({}, {}, {}), {"A": (), "B": ()}, seed=7)
    assert reveal_after_rank(receipt, output=output, run_id="run", case_id="case", collect=lambda: True)


@pytest.mark.parametrize("mismatch", ["truncated", "directory", "run", "case"])
def test_leakage_guard_requires_complete_rankings_for_the_requested_run_and_case(tmp_path, mismatch):
    output = tmp_path / "ordering"
    receipt = save_rankings(output, "run", "case", Change({}, {}, {}), {"A": (), "B": ()}, seed=7)
    if mismatch == "truncated":
        receipt = replace(receipt, files=receipt.files[:1])

    with pytest.raises(RuntimeError, match="saved"):
        reveal_after_rank(
            receipt, output=tmp_path / "other" if mismatch == "directory" else output,
            run_id="other" if mismatch == "run" else "run",
            case_id="other" if mismatch == "case" else "case",
            collect=lambda: pytest.fail("outcomes were read with an unrelated or partial receipt"),
        )


def test_ranking_inputs_are_independent_of_changed_outcomes(tmp_path, monkeypatch):
    case = "case"
    test = RankingTest(Record(case, "test.py::test", "test.py", 1, True, True, False), {})
    change = Change({}, {}, {})
    first = save_rankings(tmp_path / "one", "run", case, change, {"A": (), "B": (test,)}, seed=7)
    changed = tmp_path / "changed"
    changed.mkdir()
    (changed / "outcomes.json").write_text('{"test.py::test":true}')
    def deny_changed_reads(original):
        def checked(file, *args, **kwargs):
            if not isinstance(file, int) and Path(file).resolve().is_relative_to(changed.resolve()):
                pytest.fail("ranking attempted to open a changed outcome")
            return original(file, *args, **kwargs)
        return checked

    monkeypatch.setattr(io, "open", deny_changed_reads(io.open))
    monkeypatch.setattr(builtins, "open", deny_changed_reads(builtins.open))
    second = save_rankings(tmp_path / "two", "run", case, change, {"A": (), "B": (test,)}, seed=7)
    expected = (test.record.test_id,)
    assert [ranking.ordered_test_ids for ranking in second.rankings["B"]] == [expected] * 3
    assert second.random_orders["B"] == (expected,) * 1_000
    assert len(second.files) == 6
    assert all(path.is_file() for path, _ in second.files)
    assert first.rankings == second.rankings
    assert first.random_orders == second.random_orders
