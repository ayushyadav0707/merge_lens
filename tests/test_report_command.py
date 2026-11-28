import json
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest

from mergelens.bench.records import RunRecord, encode_record_snapshot
from mergelens.evalkit import Metrics
from mergelens.report import toy

SOURCE_ID = "1" * 32
REPORT_ID = "9" * 32
COMMIT = "a" * 40
IMAGE_ID = "sha256:" + "d" * 64
SNAPSHOT = Path(__file__).parent / "fixtures" / "toy" / "report.md"


@pytest.fixture
def saved_run(tmp_path):
    runs = tmp_path / "runs"
    source = runs / SOURCE_ID
    source.mkdir(parents=True)
    metrics = Metrics(Fraction(3, 4), 1, 1, 0.003, 0)
    scores = {name: metrics for name in ("random", "changed-file", "coverage-based")}

    def outcome(case_id, fixed, buggy, exclusion=None):
        identity = SimpleNamespace(case_id=case_id, fixed_commit=fixed, buggy_commit=buggy)
        return SimpleNamespace(
            case=SimpleNamespace(identity=identity), exclusion=exclusion,
            label_counts={} if exclusion else {"A": 1, "B": 1},
            metrics={} if exclusion else {setting: scores for setting in ("A", "B")},
        )

    toy.write_report(
        source, SOURCE_ID, COMMIT, IMAGE_ID,
        [outcome("toy-01", "b" * 40, "c" * 40), outcome("toy-02", "e" * 40, "f" * 40, "timeout")],
        dirty=False, k=3, budget_s=0.01, bootstrap_seed=953,
    )
    record = RunRecord(SOURCE_ID, COMMIT, None, {"toy": 773},
                       "2026-11-27T00:00:00+00:00", "2026-11-27T00:01:00+00:00")
    (source / "run.jsonl").write_bytes(encode_record_snapshot([record]))
    archive = source / "report.json"
    payload = json.loads(archive.read_text(encoding="utf-8"))
    for field in ("source_run_id", "settings", "rankers", "metric_definitions", "limitations"):
        payload.pop(field, None)
    for case in payload["cases"]:
        case.pop("base", None)
        case.pop("head", None)
    archive.write_text(json.dumps(payload), encoding="utf-8")
    return runs, tmp_path / "toy-reports"


def export(saved_run):
    runs, reports = saved_run
    return toy.write_saved_report(SOURCE_ID, runs_dir=runs, reports_dir=reports)


def test_toy_report_markdown_matches_snapshot(saved_run, monkeypatch):
    monkeypatch.setattr(toy.uuid, "uuid4", lambda: UUID(REPORT_ID))
    content = (export(saved_run) / "REPORT.md").read_bytes()
    assert content == SNAPSHOT.read_text(encoding="utf-8").encode("utf-8")


def test_toy_report_json_schema(saved_run, monkeypatch):
    monkeypatch.setattr(toy.uuid, "uuid4", lambda: UUID(REPORT_ID))
    payload = json.loads((export(saved_run) / "report.json").read_text(encoding="utf-8"))
    assert set(payload) == {
        "data", "run_id", "source_run_id", "git_commit", "dirty_tree", "image_id", "k", "budget_s",
        "cases", "results", "summaries", "paired_apfd", "zero_positive_cases",
        "settings", "rankers", "metric_definitions", "limitations",
    }
    assert payload["data"] == "TOY DATA"
    assert (payload["run_id"], payload["source_run_id"], payload["git_commit"]) == (REPORT_ID, SOURCE_ID, COMMIT)
    assert payload["image_id"] == IMAGE_ID
    assert payload["settings"] == {"A": "stable, unchanged tests", "B": "all stable tests"}
    assert payload["rankers"] == ["random", "changed-file", "coverage-based"]
    assert {name: spec["provisional"] for name, spec in payload["metric_definitions"].items()} == {
        "apfd": False, "recall_at_k": True, "recall_at_budget": True,
        "time_to_first_s": True, "missed_failure_rate": True,
    }
    assert payload["cases"] == [
        {"case_id": "toy-01", "buggy": "c" * 40, "fixed": "b" * 40, "base": "b" * 40, "head": "c" * 40,
         "exclusion": None, "positives": {"A": 1, "B": 1}},
        {"case_id": "toy-02", "buggy": "f" * 40, "fixed": "e" * 40, "base": "e" * 40, "head": "f" * 40,
         "exclusion": "timeout", "positives": {}},
    ]
    assert payload["results"] == [
        {"data": "TOY DATA", "case_id": "toy-01", "setting": setting, "ranker": ranker,
         "positives": 1, "apfd": 0.75, "recall_at_k": 1, "recall_at_budget": 1,
         "time_to_first_s": 0.003, "missed_failure_rate": 0}
        for setting in ("A", "B")
        for ranker in ("random", "changed-file", "coverage-based")
    ]
    for setting in ("A", "B"):
        assert payload["summaries"][setting]["coverage-based"]["apfd"] == {
            "mean": 0.75, "low": 0.75, "high": 0.75, "cases": 1, "resamples": 10_000,
        }
        assert {pair["cases"] for pair in payload["paired_apfd"][setting]} == {1}
        assert {pair["p_value"] for pair in payload["paired_apfd"][setting]} == {1}
    assert all(isinstance(item, str) and item.strip() for item in payload["limitations"])


def test_regenerating_a_report_uses_a_new_run_id(saved_run, monkeypatch):
    runs, _ = saved_run
    source = runs / SOURCE_ID
    before = {path.name: path.read_bytes() for path in source.iterdir()}
    ids = iter((UUID(REPORT_ID), UUID("8" * 32), UUID(REPORT_ID)))
    monkeypatch.setattr(toy.uuid, "uuid4", lambda: next(ids))

    first, second = export(saved_run), export(saved_run)
    assert (first.name, second.name) == (REPORT_ID, "8" * 32)
    first_files = {path.name: path.read_bytes() for path in first.iterdir()}
    with pytest.raises(toy.ReportError, match="already exists"):
        export(saved_run)

    assert {path.name: path.read_bytes() for path in first.iterdir()} == first_files
    assert {path.name: path.read_bytes() for path in source.iterdir()} == before


def test_report_requires_completed_toy_run(saved_run):
    runs, reports = saved_run
    (runs / SOURCE_ID / "run.jsonl").unlink()
    with pytest.raises(toy.ReportError, match="run.jsonl"):
        export(saved_run)
    assert not reports.exists()


def test_report_rejects_mismatched_benchmark_commit(saved_run):
    runs, reports = saved_run
    archive = runs / SOURCE_ID / "report.json"
    payload = json.loads(archive.read_bytes())
    payload["git_commit"] = "d" * 40
    archive.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(toy.ReportError, match="MergeLens commit"):
        export(saved_run)
    assert not reports.exists()


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        pytest.param("run_id", "2" * 32, "run ID", id="run-id"),
        pytest.param("data", "unknown", "labelled toy report", id="dataset-label"),
    ],
)
def test_report_rejects_mismatched_archive_metadata(saved_run, field, value, error):
    runs, reports = saved_run
    archive = runs / SOURCE_ID / "report.json"
    payload = json.loads(archive.read_bytes())
    payload[field] = value
    archive.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(toy.ReportError, match=error):
        export(saved_run)
    assert not reports.exists()


def test_report_rejects_invalid_text_before_writing(saved_run):
    runs, reports = saved_run
    archive = runs / SOURCE_ID / "report.json"
    payload = json.loads(archive.read_bytes())
    payload["cases"][0]["case_id"] = "\ud800"
    archive.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(toy.ReportError, match="Invalid saved toy run"):
        export(saved_run)
    assert not reports.exists()


def test_report_removes_partial_export_after_write_error(saved_run, monkeypatch):
    runs, reports = saved_run
    source = runs / SOURCE_ID / "report.json"
    original = source.read_bytes()
    monkeypatch.setattr(toy.uuid, "uuid4", lambda: UUID(REPORT_ID))
    open_file = Path.open

    def fail_on_json_output(path, *args, **kwargs):
        if path == reports / REPORT_ID / "report.json":
            assert (path.parent / "REPORT.md").is_file()
            raise OSError("simulated JSON write failure")
        return open_file(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", fail_on_json_output)
    with pytest.raises(toy.ReportError, match="simulated JSON write failure"):
        export(saved_run)
    assert not (reports / REPORT_ID).exists()
    assert source.read_bytes() == original


@pytest.mark.parametrize("run_id", ["../toy-01", "/tmp/path", "a" * 31, "q" * 32])
def test_report_rejects_invalid_run_id(saved_run, run_id):
    runs, reports = saved_run
    with pytest.raises(toy.ReportError, match="run ID"):
        toy.write_saved_report(run_id, runs_dir=runs, reports_dir=reports)
    assert not reports.exists()


def test_typer_report_command(saved_run, monkeypatch):
    pytest.importorskip("typer")
    from typer.testing import CliRunner

    from mergelens.bench import toy as benchmark
    from mergelens.cli import create_app

    runs, _ = saved_run
    monkeypatch.setattr(benchmark, "RUNS", runs)
    runner = CliRunner()
    success = runner.invoke(create_app(), ["report", "--run-id", SOURCE_ID])
    assert success.exit_code == 0, success.output
    directory = Path(success.stdout.strip())
    assert (directory / "REPORT.md").is_file()
    assert (directory / "report.json").is_file()

    failure = runner.invoke(create_app(), ["report", "--run-id", "../outside"])
    assert failure.exit_code == 2
    assert "run ID" in failure.output
