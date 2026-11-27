"""Write labelled toy measurements with case-level provenance."""

import csv
import json
from dataclasses import asdict, fields
from itertools import combinations
from pathlib import Path
from typing import TYPE_CHECKING

from mergelens.evalkit import Metrics, bootstrap_mean, wilcoxon_paired

if TYPE_CHECKING:
    from mergelens.bench.toy import CaseOutcome

_RANKERS = ("random", "changed-file", "coverage-based")
_METRICS = tuple(field.name for field in fields(Metrics))


def _cell(value: dict | None) -> str:
    if value is None:
        return "n/a"
    return f"{value['mean']:.5f} [{value['low']:.5f}, {value['high']:.5f}]"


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
        {"data": "TOY DATA", "case_id": item.case.identity.case_id, "setting": setting,
         "ranker": ranker, "positives": item.label_counts[setting], **asdict(metrics),
         "apfd": float(metrics.apfd) if metrics.apfd is not None else None}
        for item in outcomes
        for setting, entries in item.metrics.items()
        for ranker, metrics in entries.items()
    ]
    with (directory / "results.csv").open("x", encoding="utf-8", newline="") as stream:
        columns = ["data", "case_id", "setting", "ranker", "positives", *_METRICS]
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(scores)

    lines = [
        "# TOY DATA benchmark", "",
        f"Run ID `{run_id}`. MergeLens commit `{revision}`. Image ID `{image_id}`.",
        f"The MergeLens source tree was {'dirty' if dirty else 'clean'} at the start of the run.",
        f"Generated {len(outcomes)} cases and accepted {len(accepted)}.",
        f"Recall cut-off K was {k} and the time budget was {budget_s:g} seconds.",
        "Random uses the mean across 1,000 saved permutations per case and setting.",
        "Each interval uses 10,000 case-level resamples. The four metrics marked PROVISIONAL "
        "use the toy definitions in STATUS.md.", "",
        "| Case | Buggy commit | Fixed commit | Setting A positives | Setting B positives | Exclusion |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for case in case_rows:
        positive = case["positives"]
        lines.append(f"| {case['case_id']} | `{case['buggy']}` | `{case['fixed']}` | "
                     f"{positive.get('A', 'n/a')} | {positive.get('B', 'n/a')} | {case['exclusion'] or ''} |")

    summaries, comparisons, zero_positive_cases = {}, {}, {}
    for setting, description in (("A", "stable, unchanged tests"), ("B", "all stable tests")):
        zero_positive_cases[setting] = sum(item.label_counts.get(setting) == 0 for item in outcomes)
        lines.extend([
            "", f"## Setting {setting}", "",
            f"This setting uses {description}. Values are case means with 95% bootstrap intervals.",
            f"Cases with zero positives and undefined metrics: {zero_positive_cases[setting]}.", "",
            "| Ranker | Cases scored | APFD | Recall@K (PROVISIONAL) | Time-budget recall (PROVISIONAL) | "
            "Time to first failure in s (PROVISIONAL) | Missed-failure rate (PROVISIONAL) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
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
            cells = " | ".join(_cell(summary[metric]) for metric in _METRICS)
            count = summary["apfd"]["cases"] if summary["apfd"] else 0
            lines.append(f"| {ranker} | {count} | {cells} |")
        lines.extend(["", "### Paired APFD comparisons", "",
                      "| Methods | Cases paired | Wilcoxon W | Two-sided p |",
                      "| --- | ---: | ---: | ---: |"])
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
                lines.append(f"| {left} / {right} | {len(pairs)} | {result.statistic:g} | {result.p_value:.5f} |")
            else:
                lines.append(f"| {left} / {right} | 0 | n/a | n/a |")

    lines.extend([
        "", "## Limits", "",
        "The cases come from a deterministic toy generator. Their intervals and p-values describe the toy "
        "cases and timings. The analysis plan remains unfrozen. Timing-based metrics and coverage-ranking "
        "duration tie-breaks can vary across machines and repetitions.", "",
    ])
    with (directory / "REPORT.md").open("x", encoding="utf-8") as stream:
        stream.write("\n".join(lines))
    with (directory / "report.json").open("x", encoding="utf-8") as stream:
        json.dump({
            "data": "TOY DATA", "run_id": run_id, "git_commit": revision, "dirty_tree": dirty,
            "image_id": image_id, "k": k, "budget_s": budget_s, "cases": case_rows,
            "results": scores, "summaries": summaries, "paired_apfd": comparisons,
            "zero_positive_cases": zero_positive_cases,
        }, stream, allow_nan=False, indent=2)
        stream.write("\n")
