"""Replay and summarize the frozen study's real-case baseline archives."""

import argparse
import json
from collections import defaultdict
from dataclasses import asdict, fields
from fractions import Fraction
from pathlib import Path

from mergelens.bench.plan import BOOTSTRAP_SEED, FROZEN_PLAN_HASH
from mergelens.evalkit import Metrics, bootstrap_mean, wilcoxon_paired
from mergelens.rankers import ChangedFileRanker, CoverageRanker, RandomRanker
from mergelens.report.case import _report


_RANKERS = (RandomRanker.name, ChangedFileRanker.name, CoverageRanker.name)


def _interval(values):
    return asdict(bootstrap_mean(values, seed=BOOTSTRAP_SEED)) if values else None


def _setting(attempts, name):
    scored = [attempt["settings"][name] for attempt in attempts if name in attempt["settings"]]
    positives = [row["rankers"] for row in scored if row["positives"]]
    exact = {ranker: [Fraction(row[ranker]["apfd_exact"]) for row in positives] for ranker in _RANKERS}
    estimates = {}
    for ranker in _RANKERS:
        estimates[ranker] = {"apfd": _interval([float(value) for value in exact[ranker]])}
        for metric in fields(Metrics):
            if metric.name != "apfd":
                values = [row[ranker]["metrics"][metric.name] for row in positives]
                estimates[ranker][metric.name] = _interval([value for value in values if value is not None])
    coverage = exact[CoverageRanker.name]
    comparisons = {}
    if coverage:
        for ranker in (RandomRanker.name, ChangedFileRanker.name):
            values = exact[ranker]
            comparisons[ranker] = {
                "difference": _interval([float(x - y) for x, y in zip(values, coverage, strict=True)]),
                "wilcoxon": asdict(wilcoxon_paired(values, coverage)),
            }
    return {
        "positive_cases": len(positives), "observed_cases": len(scored),
        "undefined_apfd": len(attempts) - len(positives), "rankers": estimates,
        "coverage_headroom": _interval([float(1 - value) for value in coverage]),
        "descriptive_apfd_vs_coverage": comparisons,
    }


def _group(attempts):
    accepted = [row for row in attempts if row["case"]["status"] == "accepted"]
    scoped = [row for row in accepted if (row.get("reproduction") or {}).get("suite_modules")]
    costs = [row["cost"] for row in attempts if "ranking_overhead" in row["cost"]]
    overhead = [row["ranking_overhead"] for row in costs if row["ranking_overhead"] is not None]
    return {
        "runs": [row["source_run"]["run_id"] for row in attempts],
        "accepted": len(accepted),
        "accepted_scope_counts": {"publisher_modules": len(scoped), "checkout": len(accepted) - len(scoped)},
        "excluded": [row["case"] for row in attempts if row["case"]["status"] == "excluded"],
        "settings": {setting: _setting(attempts, setting) for setting in ("A", "B")},
        "ranking_overhead": _interval(overhead),
        "under_ten_percent": sum(value < 0.1 for value in overhead),
        "full_suite_elapsed_s": _interval([row["fixed_suite_median_s"] for row in costs]),
    }


def summarize_benchmark(attempts):
    ordered = sorted(attempts, key=lambda row: row["case"]["case_id"])
    case_ids, run_ids, projects = set(), set(), defaultdict(list)
    for attempt in ordered:
        case, run = attempt["case"], attempt["source_run"]
        if attempt["data"] != "REAL DATA" or run["plan_hash"] != FROZEN_PLAN_HASH:
            raise ValueError("Each real benchmark attempt requires the frozen analysis plan")
        case_id, run_id = case["case_id"], run["run_id"]
        if case_id in case_ids or run_id in run_ids:
            raise ValueError("Supply one finalized attempt per case and a unique run ID")
        case_ids.add(case_id)
        run_ids.add(run_id)
        projects[case["project"]].append(attempt)
    return {
        "data": "REAL DATA", "primary": "Setting B APFD", "status": "descriptive baseline checkpoint",
        "plan_hash": FROZEN_PLAN_HASH, "bootstrap_seed": BOOTSTRAP_SEED,
        "projects": {project: _group(rows) for project, rows in sorted(projects.items())},
        "pooled": _group(ordered),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    summary = summarize_benchmark(_report(archive.resolve(strict=True)) for archive in args.archives)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(summary, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
