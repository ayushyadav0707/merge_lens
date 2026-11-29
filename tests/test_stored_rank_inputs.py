"""Saved toy inputs are strict, complete, and independent of outcome files."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest

from mergelens.bench.records import TestRecord as SavedTestRecord
from mergelens.features import stored
from mergelens.features.stored import StoredInputError, load_benchmark_inputs


BASE = "a" * 40
STABLE = "test_math.py::test_ok[value|name]"
FLAKY = "test_math.py::test_flaky"
COVERAGE = Path("observations/coverage/coverage.json")
HISTORY = Path("tests.jsonl")
PROVENANCE = Path("rank-inputs.json")


def _record(test_id, *, duration, stable=True, case_id="toy-01"):
    return {
        "case_id": case_id, "test_id": test_id, "file": "test_math.py",
        "duration_s": duration, "stable": stable, "preexisting": True, "flaky": not stable,
    }


def _write_history(case, rows):
    (case / HISTORY).write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8",
    )


def _binding(case):
    return {
        "version": 1,
        "base_commit": BASE,
        "coverage_sha256": sha256((case / COVERAGE).read_bytes()).hexdigest(),
        "test_history_sha256": sha256((case / HISTORY).read_bytes()).hexdigest(),
    }


def _write_binding(case):
    (case / PROVENANCE).write_text(json.dumps(_binding(case)), encoding="utf-8")


@pytest.fixture
def saved_case(tmp_path):
    case = tmp_path / "toy-01"
    (case / COVERAGE).parent.mkdir(parents=True)
    _write_history(case, [
        _record(STABLE, duration=0.25),
        _record(FLAKY, duration=0.9, stable=False),
    ])
    (case / COVERAGE).write_text(json.dumps({"files": {
        "/repo/math_example.py": {"contexts": {
            "2": [STABLE + "|setup"],
            "5": [STABLE + "|run", "test_elsewhere.py::test_extra|run"],
            "8": ["", STABLE + "|other"],
        }},
        "/usr/local/lib/other.py": {"contexts": {"1": [FLAKY + "|run"]}},
    }}), encoding="utf-8")
    _write_binding(case)
    return case


def test_reads_only_the_bound_saved_inputs_and_includes_flaky_tests(saved_case, monkeypatch):
    (saved_case / "labels.json").write_text("unreadable outcome payload", encoding="utf-8")
    access = Counter()
    original = Path.open

    def accept_only_saved_inputs(path, *args, **kwargs):
        if path.is_relative_to(saved_case):
            relative = path.relative_to(saved_case)
            assert relative in {HISTORY, COVERAGE, PROVENANCE}, f"unexpected input read: {relative}"
            access[relative] += 1
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", accept_only_saved_inputs)
    flaky, stable = load_benchmark_inputs(saved_case, base_commit=BASE)
    assert access == {HISTORY: 1, COVERAGE: 1, PROVENANCE: 1}
    assert (flaky.record.test_id, flaky.record.flaky, flaky.record.duration_s) == (FLAKY, True, 0.9)
    assert flaky.coverage == {}
    assert (stable.record.test_id, stable.record.duration_s) == (STABLE, 0.25)
    assert stable.coverage == {"math_example.py": frozenset({2, 5})}


@pytest.mark.parametrize(("missing", "message"), [
    (COVERAGE, "missing stored coverage"),
    (HISTORY, "missing stored test history"),
])
def test_reports_missing_stored_files(saved_case, missing, message):
    (saved_case / missing).unlink()
    with pytest.raises(StoredInputError, match=message):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rejects_empty_collected_test_list(saved_case):
    _write_history(saved_case, [])
    _write_binding(saved_case)
    with pytest.raises(StoredInputError, match="empty stored test list"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rejects_duplicate_test_records(saved_case):
    row = _record(STABLE, duration=0.25)
    _write_history(saved_case, [row, row])
    _write_binding(saved_case)
    with pytest.raises(StoredInputError, match="duplicate record key"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rejects_invalid_durations(saved_case):
    _write_history(saved_case, [_record(STABLE, duration=-1)])
    _write_binding(saved_case)
    with pytest.raises(StoredInputError, match="invalid stored test history.*duration_s"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rejects_mixed_case_test_history(saved_case):
    _write_history(saved_case, [
        _record(STABLE, duration=0.25),
        _record(FLAKY, duration=0.9, stable=False, case_id="toy-02"),
    ])
    _write_binding(saved_case)
    with pytest.raises(StoredInputError, match="more than one case"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rejects_invalid_saved_coverage(saved_case):
    (saved_case / COVERAGE).write_text('{"files": []}', encoding="utf-8")
    _write_binding(saved_case)
    with pytest.raises(StoredInputError, match="invalid stored coverage.*invalid coverage file table"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rank_rejects_case_coverage_exported_only_for_changed_files(saved_case):
    binding = _binding(saved_case) | {"coverage_scope": ["math_example.py"]}
    (saved_case / PROVENANCE).write_text(json.dumps(binding), encoding="utf-8")
    with pytest.raises(StoredInputError, match="requires full base coverage"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


@pytest.mark.parametrize("linked", [HISTORY, COVERAGE, PROVENANCE, Path("observations"), Path(".")])
def test_refuses_linked_input_members(saved_case, monkeypatch, linked):
    original = Path.is_symlink

    def is_symlink(path):
        return path == saved_case / linked or original(path)

    monkeypatch.setattr(Path, "is_symlink", is_symlink)
    with pytest.raises(StoredInputError, match="symbolic link"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_legacy_case_requires_regeneration(saved_case):
    (saved_case / PROVENANCE).unlink()
    with pytest.raises(StoredInputError, match="missing stored ranking input provenance.*regenerate the toy benchmark"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_requires_the_base_revision_used_during_collection(saved_case):
    with pytest.raises(StoredInputError, match=f"stored coverage was collected at {BASE}"):
        load_benchmark_inputs(saved_case, base_commit="b" * 40)


@pytest.mark.parametrize(("artifact", "message"), [
    (COVERAGE, "stored coverage hash mismatch"),
    (HISTORY, "stored test history hash mismatch"),
])
def test_detects_changed_input_bytes(saved_case, artifact, message):
    path = saved_case / artifact
    path.write_bytes(path.read_bytes().replace(b"{", b"{ ", 1))
    with pytest.raises(StoredInputError, match=message):
        load_benchmark_inputs(saved_case, base_commit=BASE)


@pytest.mark.parametrize("changes", [
    {"version": True},
    {"version": 2},
    {"base_commit": "a" * 39},
    {"coverage_sha256": None},
    {"test_history_sha256": "h" * 64},
    {"extra": "unknown field"},
])
def test_rejects_invalid_provenance_fields(saved_case, changes):
    (saved_case / PROVENANCE).write_text(json.dumps(_binding(saved_case) | changes), encoding="utf-8")
    with pytest.raises(StoredInputError, match="invalid stored ranking input provenance"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_rejects_duplicate_provenance_keys(saved_case):
    duplicate_version = json.dumps(_binding(saved_case)).replace('"version": 1', '"version": 2, "version": 1')
    (saved_case / PROVENANCE).write_text(duplicate_version, encoding="utf-8")
    with pytest.raises(StoredInputError, match="invalid stored ranking input provenance.*duplicate JSON object key"):
        load_benchmark_inputs(saved_case, base_commit=BASE)


def test_saves_complete_history_before_provenance(saved_case, monkeypatch):
    (saved_case / HISTORY).unlink()
    (saved_case / PROVENANCE).unlink()
    records = (
        SavedTestRecord(**_record(STABLE, duration=0.25)),
        SavedTestRecord(**_record(FLAKY, duration=0.9, stable=False)),
    )
    original = Path.open

    def check_publication_order(path, mode="r", *args, **kwargs):
        if path == saved_case / PROVENANCE and mode != "rb":
            assert (saved_case / HISTORY).read_bytes().endswith(b"\n")
        return original(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", check_publication_order)
    stored.save_benchmark_inputs(saved_case, BASE, records)

    assert json.loads((saved_case / PROVENANCE).read_bytes()) == _binding(saved_case)
    assert tuple(test.record for test in load_benchmark_inputs(saved_case, base_commit=BASE)) == records[::-1]


@pytest.mark.parametrize("existing", [HISTORY, PROVENANCE])
def test_refuses_to_overwrite_published_inputs(saved_case, existing):
    absent = PROVENANCE if existing == HISTORY else HISTORY
    (saved_case / absent).unlink()
    original = (saved_case / existing).read_bytes()
    with pytest.raises(StoredInputError, match="already exists"):
        stored.save_benchmark_inputs(saved_case, BASE, [SavedTestRecord(**_record(STABLE, duration=0.1))])

    assert (saved_case / existing).read_bytes() == original
    assert not (saved_case / absent).exists()
