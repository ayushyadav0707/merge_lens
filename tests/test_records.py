import pytest

from mergelens.bench.records import FeatureRow, RankingResult, RunRecord, TestRecord as Record
from mergelens.bench.records import append_record, read_records


@pytest.mark.parametrize("duration", [True, -1, float("inf"), float("nan"), "1"])
def test_test_record_rejects_invalid_duration(duration):
    with pytest.raises(ValueError, match="duration_s"):
        Record("case", "test.py::test", "test.py", duration, True, True, False)


def test_flags_and_count_reject_integer_bool_coercion():
    with pytest.raises(ValueError):
        Record("case", "test.py::test", "test.py", 1, 1, True, False)
    with pytest.raises(ValueError):
        FeatureRow("case", "A", "test.py::test", True, False, True, None)


def test_results_require_unique_ids_and_parallel_columns():
    record = RankingResult("run", "case", "coverage", ["test"], [1], [["a"]])
    assert record.ordered_test_ids == ("test",)
    with pytest.raises(ValueError, match="contains duplicates"):
        RankingResult("run", "case", "coverage", ["test", "test"], [1, 0], [["a"], ["b"]])
    with pytest.raises(ValueError, match="same length"):
        RankingResult("run", "case", "coverage", ["test"], [1, 0], [["a"]])


def test_run_record_allows_unfrozen_toy_plan_and_validates_time():
    epoch = "2026-11-27T00:00:00+00:00"
    record = RunRecord("run", "a" * 40, None, {"toy": 777}, epoch, epoch)
    assert record.plan_hash is None
    with pytest.raises(ValueError, match="end"):
        RunRecord("run", "a" * 40, None, {"toy": 777}, epoch, "2026-11-26T23:00:00+00:00")


def test_jsonl_append_roundtrip_and_rejects_duplicates_and_bad_records(tmp_path):
    pytest.importorskip("fcntl")
    path = tmp_path / "features.jsonl"
    first = FeatureRow("case", "A", "test.py::one", True, False, 2, None)
    second = FeatureRow("case", "A", "test.py::two", False, True, 0, True)
    append_record(path, first)
    append_record(path, second)
    assert read_records(path, FeatureRow) == [first, second]
    before = path.read_bytes()
    with pytest.raises(ValueError, match="duplicate"):
        append_record(path, first)
    assert path.read_bytes() == before
    with path.open("ab") as handle:
        handle.write(b'{"case_id":"case"}\n')
    with pytest.raises(ValueError, match="line 3"):
        read_records(path, FeatureRow)
