"""Replay metrics and report a completed staged case from its saved archive."""

import argparse
import json
import math
import re
from dataclasses import asdict
from hashlib import sha256
from html import escape
from pathlib import Path

from mergelens.bench.case import BUDGET_S, TOP_K
from mergelens.bench.manifest import CaseRecord, parse_manifest_snapshot
from mergelens.bench.plan import frozen_cutoffs, verify_frozen_plan
from mergelens.bench.records import RankingResult, RunRecord, TestRecord, parse_record_snapshot, unique_json_object
from mergelens.evalkit import mean_metrics, score_order
from mergelens.rankers import RANDOM_SHUFFLES, ChangedFileRanker, CoverageRanker, RandomRanker
from mergelens.report.toy import _METRIC_TITLES, _write_outputs


_RANKERS = (RandomRanker.name, ChangedFileRanker.name, CoverageRanker.name)
_SETTINGS = ("A", "B")
_DATA_LABELS = {"toy": "TOY DATA", "generated": "TOY DATA", "bugsinpy": "REAL DATA",
                "pybughive": "REAL DATA", "synthetic": "SYNTHETIC"}


class CaseReportError(ValueError):
    """The saved case cannot be exported."""


def _object(contents: bytes) -> dict:
    value = json.loads(contents, object_pairs_hook=unique_json_object)
    if not isinstance(value, dict):
        raise CaseReportError("Expected a JSON object in the staged case")
    return value


def _replay_settings(read, run: RunRecord, case: CaseRecord) -> dict:
    labels = _object(read("labels.json"))
    history = read("tests.jsonl")
    binding = _object(read("rank-inputs.json"))
    if (
        binding["version"] != 1 or binding["base_commit"] != case.fixed_commit
        or binding["test_history_sha256"] != sha256(history).hexdigest()
    ):
        raise CaseReportError("Test history differs from the saved fixed ranking inputs")
    tests = parse_record_snapshot(history, TestRecord)
    if any(test.case_id != case.case_id for test in tests):
        raise CaseReportError("Test history contains another case")
    stable = {test.test_id: test for test in tests if test.stable}
    scope = _object(read("reproduction.json")).get("suite_modules", [])
    if scope and {test.test_id.split("::", 1)[0] for test in tests} != set(scope):
        raise CaseReportError("Saved test IDs disagree with the pinned suite modules")
    if len(stable) != case.stable_count or set(labels) != set(_SETTINGS):
        raise CaseReportError("Archived settings or stable test count disagree with the manifest")

    results = {}
    for setting in _SETTINGS:
        durations = {node: test.duration_s for node, test in stable.items() if setting == "B" or test.preexisting}
        k, budget_s = frozen_cutoffs(durations) if run.plan_hash is not None else (TOP_K, BUDGET_S)
        observed = labels[setting]
        if (
            not isinstance(observed, dict) or set(observed) != set(durations)
            or any(type(value) is not bool for value in observed.values())
        ):
            raise CaseReportError(f"Setting {setting} labels differ from its stable test IDs")
        prefix = f"ordering/{setting}"
        rankings = parse_record_snapshot(read(f"{prefix}/rankings.jsonl"), RankingResult)
        if tuple(row.ranker for row in rankings) != _RANKERS or any(
            row.run_id != run.run_id or row.case_id != case.case_id for row in rankings
        ):
            raise CaseReportError(f"Setting {setting} rankings belong to a different run, case or ranker set")
        orders = json.loads(read(f"{prefix}/random-orders.json"))
        if (
            not isinstance(orders, list) or len(orders) != RANDOM_SHUFFLES
            or any(not isinstance(order, list) for order in orders)
            or tuple(orders[0]) != rankings[0].ordered_test_ids
        ):
            raise CaseReportError(f"Setting {setting} random permutations disagree with the saved ranking")
        rankers = {}
        for row in rankings:
            if run.plan_hash is not None and row.ranker != RandomRanker.name:
                ranked = list(zip(row.ordered_test_ids, row.scores, strict=True))
                if ranked != sorted(ranked, key=lambda entry: (-entry[1], entry[0])):
                    raise CaseReportError(f"Setting {setting} rankings violate the frozen test ID tie break")
            samples = orders if row.ranker == RandomRanker.name else (row.ordered_test_ids,)
            metrics = mean_metrics(
                score_order(order, observed, durations, k=k, budget_s=budget_s) for order in samples
            )
            rankers[row.ranker] = {
                "ranking": asdict(row), "sample_count": len(samples),
                "metrics": {**asdict(metrics), "apfd": float(metrics.apfd) if metrics.apfd is not None else None},
                "apfd_exact": str(metrics.apfd) if metrics.apfd is not None else None,
            }
        results[setting] = {"positives": sum(observed.values()), "labels": observed, "rankers": rankers}
        if run.plan_hash is not None:
            results[setting]["cutoffs"] = {"k": k, "budget_s": str(budget_s)}
    if any(labels["B"][node] != value for node, value in labels["A"].items()):
        raise CaseReportError("Settings disagree on the outcome of a shared test")
    if bool(results["B"]["positives"]) != (case.status == "accepted"):
        raise CaseReportError("Setting B positives disagree with the recorded outcome")
    return results


def _report(archive: Path) -> dict:
    hashes = {}

    def read(name: str) -> bytes:
        path = archive / name
        if path.resolve() != path or not path.is_file():
            raise CaseReportError(f"Missing or unsafe archive file {name}")
        contents = path.read_bytes()
        hashes[name] = sha256(contents).hexdigest()
        return contents

    [run] = parse_record_snapshot(read("run.jsonl"), RunRecord)
    [case] = parse_manifest_snapshot(read("cases.jsonl"))
    if run.plan_hash is not None and verify_frozen_plan(read("analysis-plan.md")) != run.plan_hash:
        raise CaseReportError("Archived analysis plan hash disagrees with the RunRecord")
    identity = {"run_id": run.run_id, "case_id": case.case_id}
    cost = _object(read("case-evidence.json"))
    if any(cost[key] != value for key, value in (identity | {
        "status": case.status, "exclusion_reason": case.exclusion_reason,
    }).items()):
        raise CaseReportError("Case cost evidence disagrees with the run or manifest")
    for key in ("case_elapsed_s", "sandbox_elapsed_s"):
        value = cost[key]
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise CaseReportError(f"Invalid case cost field {key}")
    if (cost["sandbox_elapsed_s"] > cost["case_elapsed_s"]
            or type(cost["artifact_bytes"]) is not int or cost["artifact_bytes"] < 0):
        raise CaseReportError("Invalid sandbox time or artifact size")
    details = None
    if case.status == "excluded":
        exclusion = _object(read("exclusion.json"))
        if exclusion["reason"] != case.exclusion_reason or not isinstance(exclusion["details"], str):
            raise CaseReportError("Excluded case details disagree with the manifest")
        details = exclusion["details"]
    scored = case.status == "accepted" or case.exclusion_reason == "no failing test"
    if run.plan_hash is not None and (scored or "ranking_elapsed_s" in cost):
        ranking, suite, overhead = (cost[key] for key in (
            "ranking_elapsed_s", "fixed_suite_median_s", "ranking_overhead",
        ))
        if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
               or value > cost["case_elapsed_s"] for value in (ranking, suite)):
            raise CaseReportError("Invalid frozen-plan elapsed time")
        if overhead != (ranking / suite if suite else None):
            raise CaseReportError("Frozen-plan ranking overhead disagrees with the recorded times")
        baselines = [_object(read(f"observations/baseline-{i}/execution.json"))["elapsed_s"] for i in range(1, 4)]
        if suite != sorted(baselines)[1]:
            raise CaseReportError("Frozen-plan suite time disagrees with the fixed baselines")
    reproduction = None
    path = archive / "reproduction.json"
    if scored or path.exists() or path.is_symlink():
        reproduction = _object(read("reproduction.json"))
        if any(reproduction[key] != value for key, value in (identity | {
            "fixed_commit": case.fixed_commit, "buggy_commit": case.buggy_commit,
        }).items()) or not re.fullmatch(r"[0-9a-f]{64}", reproduction["patch_sha256"]):
            raise CaseReportError("Reverse patch provenance disagrees with the run or case")
    settings = _replay_settings(read, run, case) if scored else {}
    return {
        "data": _DATA_LABELS.get(case.source.casefold(), "CASE DATA"),
        "source_run": {"run_id": run.run_id, "git_commit": run.git_commit, "plan_hash": run.plan_hash,
                       "seeds": dict(run.seeds), "start_time": run.start_time, "end_time": run.end_time},
        "case": asdict(case), "cost": cost, "reproduction": reproduction,
        "exclusion_detail": details, "settings": settings,
        "cutoffs": (
            {"provisional": False, "by_setting": {name: row["cutoffs"] for name, row in settings.items()}}
            if run.plan_hash is not None else {"k": TOP_K, "budget_s": BUDGET_S, "provisional": True}
        ),
        "input_sha256": hashes,
    }


def _inline(value) -> str:
    return escape(" ".join(str(value).split())).replace("`", "&#96;").replace("|", r"\|")


def _markdown(report: dict) -> str:
    case, cost, run = report["case"], report["cost"], report["source_run"]
    lines = [
        f"# {report['data']} staged case report", "",
        f"Project `{_inline(case['project'])}`, case `{_inline(case['case_id'])}`, run `{_inline(run['run_id'])}`.",
        f"MergeLens commit `{run['git_commit']}`.",
        f"Dataset `{_inline(case['source'])}` at `{_inline(case['source_revision'])}`.",
        f"Fixed commit `{_inline(case['fixed_commit'])}` and buggy commit `{_inline(case['buggy_commit'])}`.",
        f"Image `{_inline(case['image_digest'])}`, Python `{_inline(case['python_version'])}`, "
        f"lock SHA-256 `{_inline(case['lockfile_hash'])}`.",
        f"Outcome **{case['status']}**.",
        f"Elapsed case time {cost['case_elapsed_s']:.3f} s, sandbox time {cost['sandbox_elapsed_s']:.3f} s, "
        f"and {cost['artifact_bytes']:,} logical artifact bytes.", "",
    ]
    if report["exclusion_detail"] is not None:
        lines.extend([f"Exclusion **{case['exclusion_reason']}**. {_inline(report['exclusion_detail'])}", ""])
    if report["reproduction"] is not None:
        lines.extend([f"Applied patch SHA-256 `{report['reproduction']['patch_sha256']}`.", ""])
        if modules := report["reproduction"].get("suite_modules"):
            lines.extend(["Suite scope includes these publisher-pinned test modules.", "",
                          *(f"- `{_inline(module)}`" for module in modules), ""])
    if run["plan_hash"] is not None:
        lines.extend([f"Frozen analysis plan SHA-256 `{run['plan_hash']}`.", ""])
        if cost.get("ranking_overhead") is not None:
            lines.extend([
                f"Ranking pipeline took {cost['ranking_elapsed_s']:.3f} s "
                f"({cost['ranking_overhead']:.2%} of the median fixed suite time).", "",
            ])
    if report["settings"]:
        cutoffs = report["cutoffs"]
        if cutoffs["provisional"]:
            lines.extend([f"PROVISIONAL cutoffs use K={cutoffs['k']} and {cutoffs['budget_s']:g} seconds.", ""])
        for setting, details in report["settings"].items():
            setting_cutoffs = (
                [f"Frozen cutoffs use K={details['cutoffs']['k']} and {details['cutoffs']['budget_s']} seconds.", ""]
                if not cutoffs["provisional"] else []
            )
            lines.extend([
                f"## Setting {setting}", "",
                f"{details['positives']} positive labels across {len(details['labels'])} tests.", "",
                *setting_cutoffs,
                "| Ranker | Samples | " + " | ".join(_METRIC_TITLES.values()) + " |",
                "| --- | ---: | " + " | ".join(["---:"] * len(_METRIC_TITLES)) + " |",
            ])
            for name, row in details["rankers"].items():
                values = [row["metrics"][metric] for metric in _METRIC_TITLES]
                cells = ["n/a" if value is None else f"{value:.5f}" for value in values]
                lines.append(f"| {name} | {row['sample_count']} | " + " | ".join(cells) + " |")
            lines.append("")
    else:
        lines.extend(["The attempt ended before label scoring.", ""])
    lines.append("[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.")
    return "\n".join(lines) + "\n"


def write_case_report(archive: Path, output: Path) -> Path:
    if archive.is_symlink() or not archive.is_dir():
        raise CaseReportError("Expected a completed staged case archive")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    archive, output = archive.resolve(), output.resolve()
    if output.is_relative_to(archive) or archive.is_relative_to(output):
        raise CaseReportError("Report output and source archive must be disjoint")
    try:
        report = _report(archive)
        outputs = {
            "REPORT.md": _markdown(report).encode("utf-8"),
            "report.json": (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"),
        }
    except (KeyError, TypeError, ValueError, OSError, RecursionError, OverflowError) as error:
        raise CaseReportError(f"Invalid staged case archive: {error}") from error
    output.mkdir(parents=True)
    try:
        _write_outputs(output, outputs)
    except OSError:
        output.rmdir()
        raise
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(write_case_report(args.archive, args.output))
    except (CaseReportError, OSError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
