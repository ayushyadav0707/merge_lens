"""Write labelled toy measurements with case-level provenance."""

import csv
import json
import re
import uuid
from dataclasses import asdict, fields
from itertools import combinations
from pathlib import Path
from typing import TYPE_CHECKING

from mergelens.bench.records import RunRecord, parse_record_snapshot, unique_json_object
from mergelens.evalkit import Metrics, bootstrap_mean, wilcoxon_paired

if TYPE_CHECKING:
    from mergelens.bench.toy import CaseOutcome

_TOY_DATA = "TOY DATA"
_RANKERS = ("random", "changed-file", "coverage-based")
_SETTINGS = {"A": "stable, unchanged tests", "B": "all stable tests"}
_METRICS = tuple(field.name for field in fields(Metrics))
_METRIC_TITLES = {
    "apfd": "APFD",
    "recall_at_k": "Recall@K",
    "recall_at_budget": "Time-budget recall",
    "time_to_first_s": "Time to first failure in s",
    "missed_failure_rate": "Missed-failure rate",
}
_LIMITATIONS = (
    "The cases come from a deterministic toy generator.",
    "The intervals and p-values describe these toy cases and timings.",
    "The analysis plan remains unfrozen.",
    "Timing-based metrics and coverage-ranking duration tie-breaks can vary across machines and repetitions.",
)


class ReportError(ValueError):
    """A saved toy run cannot be exported."""


def _cell(value: dict | None) -> str:
    if value is None:
        return "n/a"
    return f"{value['mean']:.5f} [{value['low']:.5f}, {value['high']:.5f}]"


def _report_document(saved: dict, run_id: str, source_run_id: str | None) -> dict:
    cases = []
    for case in saved["cases"]:
        base, head = case["fixed"], case["buggy"]
        if not all(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit)
                   for commit in (base, head)):
            raise ValueError(f"Case {case['case_id']} must record full Git object IDs for fixed and buggy commits")
        cases.append({**case, "base": base, "head": head})
    return {
        "data": _TOY_DATA,
        "run_id": run_id,
        "source_run_id": source_run_id,
        "git_commit": saved["git_commit"],
        "dirty_tree": saved["dirty_tree"],
        "image_id": saved["image_id"],
        "k": saved["k"],
        "budget_s": saved["budget_s"],
        "cases": cases,
        "results": saved["results"],
        "summaries": saved["summaries"],
        "paired_apfd": saved["paired_apfd"],
        "zero_positive_cases": saved["zero_positive_cases"],
        "settings": _SETTINGS,
        "rankers": list(_RANKERS),
        "metric_definitions": {
            metric: {"name": _METRIC_TITLES[metric], "provisional": metric != "apfd"}
            for metric in _METRICS
        },
        "limitations": list(_LIMITATIONS),
    }


def _markdown(report: dict) -> str:
    cases = report["cases"]
    accepted = sum(case["exclusion"] is None for case in cases)
    tree = "dirty" if report["dirty_tree"] else "clean"
    lines = [
        f"# {_TOY_DATA} benchmark", "",
        f"Run ID `{report['run_id']}`.",
    ]
    if report["source_run_id"] is not None:
        lines.append(f"Source benchmark run ID `{report['source_run_id']}`.")
    lines.extend([
        f"MergeLens commit `{report['git_commit']}`. Image ID `{report['image_id']}`.",
        f"The MergeLens source tree was {tree} at the start of the run.",
        f"Generated {len(cases)} cases and accepted {accepted}.",
        f"Recall cut-off K was {report['k']} and the time budget was {report['budget_s']:g} seconds.",
        "Random uses the mean across 1,000 saved permutations per case and setting.",
        "Each interval uses 10,000 case-level resamples. The four metrics marked PROVISIONAL "
        "use the toy definitions in STATUS.md.", "",
        f"## {_TOY_DATA} case commits and exclusions", "",
        "Base is the fixed revision used for coverage. "
        "Head identifies the buggy revision targeted by the reverse patch.", "",
        "| Case | Base (fixed commit) | Head (buggy commit) | Setting A positives | Setting B positives | Exclusion |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ])
    for case in cases:
        positive = case["positives"]
        lines.append(f"| {case['case_id']} | `{case['base']}` | `{case['head']}` | "
                     f"{positive.get('A', 'n/a')} | {positive.get('B', 'n/a')} | {case['exclusion'] or ''} |")

    metric_titles = [
        spec["name"] + (" (PROVISIONAL)" if spec["provisional"] else "")
        for spec in report["metric_definitions"].values()
    ]
    for setting, description in report["settings"].items():
        lines.extend([
            "", f"## Setting {setting}", "",
            f"This setting uses {description}. Values are case means with 95% bootstrap intervals.",
            f"Cases with zero positives and undefined metrics: {report['zero_positive_cases'][setting]}.", "",
            f"### {_TOY_DATA} metrics for Setting {setting}", "",
            "| Ranker | Cases scored | " + " | ".join(metric_titles) + " |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
        for ranker in report["rankers"]:
            summary = report["summaries"][setting][ranker]
            cells = " | ".join(_cell(summary[metric]) for metric in _METRICS)
            count = summary["apfd"]["cases"] if summary["apfd"] else 0
            lines.append(f"| {ranker} | {count} | {cells} |")

        lines.extend([
            "", f"### {_TOY_DATA} paired APFD comparisons for Setting {setting}", "",
            "| Methods | Cases paired | Wilcoxon W | Two-sided p |",
            "| --- | ---: | ---: | ---: |",
        ])
        pairs = {(pair["left"], pair["right"]): pair for pair in report["paired_apfd"][setting]}
        for left, right in combinations(report["rankers"], 2):
            pair = pairs.get((left, right))
            if pair is None:
                lines.append(f"| {left} / {right} | 0 | n/a | n/a |")
            else:
                lines.append(f"| {left} / {right} | {pair['cases']} | "
                             f"{pair['statistic']:g} | {pair['p_value']:.5f} |")

    lines.extend(["", f"## {_TOY_DATA} limitations", ""])
    lines.extend(f"- {limitation}" for limitation in report["limitations"])
    return "\n".join(lines) + "\n"


def _render(report: dict) -> dict[str, bytes]:
    return {
        "REPORT.md": _markdown(report).encode("utf-8"),
        "report.json": (json.dumps(report, allow_nan=False, indent=2) + "\n").encode("utf-8"),
    }


def _write_outputs(directory: Path, outputs: dict[str, bytes]) -> None:
    created = []
    try:
        for name, contents in outputs.items():
            path = directory / name
            with path.open("xb") as stream:
                created.append(path)
                stream.write(contents)
    except OSError:
        for path in created:
            path.unlink()
        raise


def write_saved_report(run_id: str, *, runs_dir: Path, reports_dir: Path) -> Path:
    """Export a completed local toy run under a fresh report run ID."""
    if not re.fullmatch(r"[0-9a-f]{32}", run_id):
        raise ReportError("A toy run ID must be 32 lowercase hexadecimal characters.")
    source = runs_dir / run_id
    if runs_dir.is_symlink() or source.is_symlink() or not source.is_dir():
        raise ReportError(f"No saved toy benchmark directory for run ID {run_id}.")
    marker, archive = source / "run.jsonl", source / "report.json"
    for artifact in (marker, archive):
        if artifact.is_symlink() or not artifact.is_file():
            raise ReportError(f"Missing or unsafe {artifact.name} for toy run {run_id}.")

    report_id = uuid.uuid4().hex
    try:
        records = parse_record_snapshot(marker.read_bytes(), RunRecord)
        saved = json.loads(archive.read_bytes(), object_pairs_hook=unique_json_object)
        if not isinstance(saved, dict) or saved.get("data") != _TOY_DATA:
            raise ValueError("report.json must contain a labelled toy report")
        if (len(records) != 1 or records[0].run_id != run_id or saved["run_id"] != run_id
                or records[0].git_commit != saved["git_commit"]):
            raise ValueError("run.jsonl and report.json disagree on the run ID or MergeLens commit")
        outputs = _render(_report_document(saved, report_id, run_id))
    except (OSError, KeyError, TypeError, ValueError, RecursionError) as error:
        raise ReportError(f"Invalid saved toy run {run_id}: {error}") from error

    if reports_dir.is_symlink():
        raise ReportError(f"Unsafe toy report directory: {reports_dir}")
    directory = reports_dir / report_id
    try:
        reports_dir.mkdir(parents=True, exist_ok=True)
        directory.mkdir()
    except FileExistsError as error:
        raise ReportError(f"Toy report destination already exists: {error.filename}") from error
    except OSError as error:
        raise ReportError(f"Could not create toy report directory: {error}") from error
    try:
        _write_outputs(directory, outputs)
    except OSError as error:
        directory.rmdir()
        raise ReportError(f"Could not write toy report: {error}") from error
    return directory


def write_report(
    directory: Path,
    run_id: str,
    revision: str,
    image_id: str,
    outcomes: list["CaseOutcome"],
    *,
    dirty: bool,
    k: int,
    budget_s: float,
    bootstrap_seed: int,
) -> None:
    accepted = [outcome for outcome in outcomes if outcome.exclusion is None]
    case_rows = [
        {
            "case_id": item.case.identity.case_id,
            "buggy": item.case.identity.buggy_commit,
            "fixed": item.case.identity.fixed_commit,
            "exclusion": item.exclusion,
            "positives": item.label_counts,
        }
        for item in outcomes
    ]
    scores = [
        {"data": _TOY_DATA, "case_id": item.case.identity.case_id, "setting": setting,
         "ranker": ranker, "positives": item.label_counts[setting], **asdict(metrics),
         "apfd": float(metrics.apfd) if metrics.apfd is not None else None}
        for item in outcomes
        for setting, entries in item.metrics.items()
        for ranker, metrics in entries.items()
    ]

    summaries, comparisons, zero_positive_cases = {}, {}, {}
    for setting in _SETTINGS:
        zero_positive_cases[setting] = sum(item.label_counts.get(setting) == 0 for item in outcomes)
        summaries[setting] = {}
        for ranker in _RANKERS:
            summary = {}
            for metric in _METRICS:
                values = [
                    value for row in scores if row["setting"] == setting and row["ranker"] == ranker
                    and (value := row[metric]) is not None
                ]
                summary[metric] = asdict(bootstrap_mean(values, seed=bootstrap_seed)) if values else None
            summaries[setting][ranker] = summary
        comparisons[setting] = []
        for left, right in combinations(_RANKERS, 2):
            pairs = [
                (entries[left].apfd, entries[right].apfd)
                for item in accepted if (entries := item.metrics.get(setting))
                and entries[left].apfd is not None and entries[right].apfd is not None
            ]
            if pairs:
                left_values, right_values = zip(*pairs)
                result = wilcoxon_paired(left_values, right_values)
                comparisons[setting].append({"left": left, "right": right, "cases": len(pairs), **asdict(result)})

    saved = {
        "git_commit": revision, "dirty_tree": dirty, "image_id": image_id, "k": k, "budget_s": budget_s,
        "cases": case_rows, "results": scores, "summaries": summaries, "paired_apfd": comparisons,
        "zero_positive_cases": zero_positive_cases,
    }
    outputs = _render(_report_document(saved, run_id, None))
    with (directory / "results.csv").open("x", encoding="utf-8", newline="") as stream:
        columns = ["data", "case_id", "setting", "ranker", "positives", *_METRICS]
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(scores)
    _write_outputs(directory, outputs)
