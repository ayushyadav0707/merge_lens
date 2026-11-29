"""Freeze held-out study folds, rank without real labels, then score saved orders."""

import argparse
import hashlib
import json
import subprocess
from dataclasses import asdict, fields
from datetime import datetime
from fractions import Fraction
from pathlib import Path

from mergelens.bench.case import _write_json
from mergelens.bench.manifest import parse_manifest_snapshot
from mergelens.bench.plan import FROZEN_PLAN_HASH, frozen_cutoffs
from mergelens.bench.records import FeatureRow, RunRecord, TestRecord, parse_record_snapshot
from mergelens.evalkit import Metrics, score_order, wilcoxon_paired
from mergelens.rankers.learned import FixedSignals, LogisticRanker, StudyCase, freeze_folds
from mergelens.report.benchmark import _interval
from mergelens.report.case import _report


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path):
    return json.loads(path.read_bytes())


def commit_time(path: Path, revision: str) -> datetime:
    contents = path.read_bytes()
    git_object = b"commit " + str(len(contents)).encode() + b"\0" + contents
    if hashlib.sha1(git_object).hexdigest() != revision:
        raise ValueError("Archived Git commit object has a different identity")
    header = contents.split(b"\n\n", 1)[0]
    committer, = [line for line in header.splitlines() if line.startswith(b"committer ")]
    _, epoch, offset = committer.rsplit(b" ", 2)
    zone = datetime.strptime(offset.decode("ascii"), "%z").tzinfo
    return datetime.fromtimestamp(int(epoch), tz=zone)


def real_inputs(archive: Path):
    [case] = parse_manifest_snapshot((archive / "cases.jsonl").read_bytes())
    [run] = parse_record_snapshot((archive / "run.jsonl").read_bytes(), RunRecord)
    if case.status != "accepted" or case.source != "PyBugHive" or run.plan_hash != FROZEN_PLAN_HASH:
        raise ValueError(f"Expected an accepted frozen-plan archive: {archive}")
    binding = read(archive / "rank-inputs.json")
    history = archive / "tests.jsonl"
    if binding["base_commit"] != case.fixed_commit or binding["test_history_sha256"] != digest(history):
        raise ValueError("Real history has different fixed provenance")
    if binding["coverage_sha256"] != digest(archive / "observations/coverage/coverage.json"):
        raise ValueError("Real coverage has different fixed provenance")
    tests = parse_record_snapshot(history.read_bytes(), TestRecord)
    if any(row.case_id != case.case_id for row in tests):
        raise ValueError("Real history contains a different case")
    signals = {}
    for setting in ("A", "B"):
        expected = {test.test_id: test for test in tests if test.stable and (setting == "B" or test.preexisting)}
        path = archive / f"ordering/{setting}/features.jsonl"
        features = parse_record_snapshot(path.read_bytes(), FeatureRow)
        if (len(features) != len(expected) or {row.test_id for row in features} != expected.keys()
                or any(row.case_id != case.case_id or row.setting != setting for row in features)):
            raise ValueError("Real features and stable test IDs disagree")
        signals[setting] = [FixedSignals.from_feature(row, duration_s=expected[row.test_id].duration_s)
                            for row in features]
    return case, run, signals


def freeze(config: dict, output: Path):
    synthetic, real, training, evaluation = [], [], {}, {}
    protected = set(config["protected_revisions"])
    for directory in map(Path, config["synthetic"]):
        corpus = read(directory / "corpus.json")
        if (corpus["data"], corpus["setting"]) != ("SYNTHETIC", "M"):
            raise ValueError("Only Setting M synthetic corpora are eligible")
        commit = directory / "source.commit"
        timestamp = datetime.fromisoformat(corpus["timestamp"])
        if commit.is_file() and commit_time(commit, corpus["revision"]) != timestamp:
            raise ValueError("Synthetic corpus timestamp differs from its source commit")
        for row in corpus["attempts"]:
            if row["status"] != "killed":
                continue
            case_id = row["case_id"]
            if Path(case_id).name != case_id or (row["data"], row["setting"]) != ("SYNTHETIC", "M"):
                raise ValueError("Invalid synthetic training case")
            case_dir = directory / case_id
            features = case_dir / "fixed-ranking.json"
            if digest(features) != row["ranking_sha256"]:
                raise ValueError("Synthetic training features changed")
            labels = case_dir / "labels.json"
            training[case_id] = {"directory": str(case_dir), "features": digest(features), "labels": digest(labels)}
            synthetic.append(StudyCase(case_id, corpus["project"], corpus["revision"],
                                       timestamp, "SYNTHETIC"))
    for entry in config["real"]:
        archive = Path(entry["archive"]).resolve(strict=True)
        case, run, _ = real_inputs(archive)
        if "commit" in entry:
            stamp = commit_time(Path(entry["commit"]), case.fixed_commit).isoformat()
        else:
            repository = Path(entry["repository"]).resolve(strict=True)
            stamp = subprocess.check_output(["git", f"--git-dir={repository}", "show", "-s", "--format=%cI",
                                            case.fixed_commit], text=True, timeout=15).strip()
        real.append(StudyCase(case.case_id, case.project, case.fixed_commit, datetime.fromisoformat(stamp), "REAL DATA"))
        protected.update((case.fixed_commit, case.buggy_commit))
        evaluation[case.case_id] = {"archive": str(archive), "run_id": run.run_id, "inputs": {
            name: digest(archive / name) for name in ("cases.jsonl", "run.jsonl", "rank-inputs.json", "tests.jsonl",
                                                    "ordering/A/features.jsonl", "ordering/B/features.jsonl")}}
    folds = freeze_folds(synthetic, real, protected_revisions=protected)
    def serialize(item, key):
        return {**asdict(item), key: getattr(item, key).isoformat()}
    _write_json(output, {"plan_hash": FROZEN_PLAN_HASH, "protected_revisions": sorted(protected),
                         "synthetic_cases": [serialize(item, "timestamp") for item in synthetic],
                         "real_cases": [serialize(item, "timestamp") for item in real],
                         "folds": [serialize(fold, "cutoff") for fold in folds],
                         "training": training, "evaluation": evaluation})


def rank(membership: Path, output: Path):
    frozen = read(membership)
    def restore(item):
        return StudyCase(**(item | {"timestamp": datetime.fromisoformat(item["timestamp"])}))
    folders = freeze_folds([restore(item) for item in frozen["synthetic_cases"]],
                           [restore(item) for item in frozen["real_cases"]],
                           protected_revisions=set(frozen["protected_revisions"]))
    replay = json.loads(json.dumps([{**asdict(fold), "cutoff": fold.cutoff.isoformat()} for fold in folders]))
    if replay != frozen["folds"] or frozen["plan_hash"] != FROZEN_PLAN_HASH:
        raise ValueError("Pinned folds differ from the frozen leakage rules")
    output.mkdir()
    fold_results = {}
    for fold in folders:
        features, labels = [], []
        for case_id in fold.training:
            entry = frozen["training"][case_id]
            case = Path(entry["directory"])
            features_path, labels_path = case / "fixed-ranking.json", case / "labels.json"
            if digest(features_path) != entry["features"] or digest(labels_path) != entry["labels"]:
                raise ValueError("Pinned synthetic inputs changed")
            raw_features, raw_labels = read(features_path), read(labels_path)
            if any((row["data"], row["setting"]) != ("SYNTHETIC", "M") for row in (raw_features, raw_labels)):
                raise ValueError("Training requires synthetic Setting M rows")
            rows = [FixedSignals(row["test_id"], tuple(row["values"])) for row in raw_features["rows"]]
            outcomes = raw_labels["labels"]
            if (len(rows) != len(outcomes) or {row.test_id for row in rows} != outcomes.keys()
                    or any(type(value) is not bool for value in outcomes.values()) or not any(outcomes.values())):
                raise ValueError("Synthetic features and killed-test labels disagree")
            features.extend(rows)
            labels.extend(outcomes[row.test_id] for row in rows)
        if set(labels) != {False, True}:
            fold_results[fold.project] = {"status": "unscorable", "reason": "fewer than two eligible training classes"}
            continue
        model = LogisticRanker(features, labels)
        saved = {}
        for case_id in fold.evaluation:
            record = frozen["evaluation"][case_id]
            archive = Path(record["archive"])
            if any(digest(archive / name) != expected for name, expected in record["inputs"].items()):
                raise ValueError("Pinned real fixed inputs changed")
            case, run, signal_sets = real_inputs(archive)
            if (case.case_id, run.run_id) != (case_id, record["run_id"]):
                raise ValueError("Wrong evaluation run")
            path = output / f"{case_id}.json"
            _write_json(path, {"data": "REAL DATA", "case_id": case_id, "run_id": run.run_id,
                               "settings": {name: [asdict(row) for row in model.rank(signals)]
                                            for name, signals in signal_sets.items()}})
            saved[case_id] = digest(path)
        fold_results[fold.project] = {"status": "ranked", "orders": saved, "training_rows": len(labels)}
    _write_json(output / "receipt.json", {"membership_sha256": digest(membership),
                                         "leakage_check": "passed", "folds": fold_results})


def score(membership: Path, orders: Path, output: Path):
    frozen, receipt = read(membership), read(orders / "receipt.json")
    if receipt["membership_sha256"] != digest(membership) or receipt["leakage_check"] != "passed":
        raise ValueError("Run the frozen leakage check and ranking first")
    case_results = {}
    for fold in frozen["folds"]:
        status = receipt["folds"][fold["project"]]
        if status["status"] != "ranked":
            continue
        if set(fold["evaluation"]) != status["orders"].keys():
            raise ValueError("Learned ranking is missing a held-out case")
        for case_id, expected in status["orders"].items():
            path = orders / f"{case_id}.json"
            if digest(path) != expected:
                raise ValueError("Learned order changed after ranking")
            archive = Path(frozen["evaluation"][case_id]["archive"])
            case, run, features = real_inputs(archive)
            ranked = read(path)
            if (ranked["case_id"], ranked["run_id"]) != (case.case_id, run.run_id):
                raise ValueError("Learned order belongs to a different run")
            baseline = _report(archive)
            cases = {}
            for setting, rows in ranked["settings"].items():
                observed = baseline["settings"][setting]
                durations = {row.test_id: row.values[3] for row in features[setting]}
                k, budget = frozen_cutoffs(durations)
                metrics = score_order([row["test_id"] for row in rows], observed["labels"], durations,
                                      k=k, budget_s=budget)
                cases[setting] = {"positives": observed["positives"],
                                  "learned": {**asdict(metrics), "apfd": float(metrics.apfd) if metrics.apfd else None,
                                              "apfd_exact": str(metrics.apfd) if metrics.apfd else None},
                                  "baselines": {name: value["apfd_exact"]
                                                for name, value in observed["rankers"].items()}}
            case_results[case_id] = {"project": case.project, "run_id": run.run_id, "settings": cases}

    def summarize(cases):
        values = {}
        for setting in ("A", "B"):
            rows = [case["settings"][setting] for case in cases]
            usable = [row for row in rows if row["positives"]]
            learned = [Fraction(row["learned"]["apfd_exact"]) for row in usable]
            comparisons = {}
            for name in ("random", "changed-file", "coverage-based"):
                baseline = [Fraction(row["baselines"][name]) for row in usable]
                if baseline:
                    comparisons[name] = {"difference": _interval([float(x-y) for x, y in zip(learned, baseline, strict=True)]),
                                         "wilcoxon": asdict(wilcoxon_paired(learned, baseline))}
            adjusted = 0.0
            sorted_p = sorted((row["wilcoxon"]["p_value"], name) for name, row in comparisons.items())
            for index, (p, name) in enumerate(sorted_p):
                adjusted = max(adjusted, min(1.0, p * (len(sorted_p) - index)))
                comparisons[name]["holm_p"] = adjusted
            values[setting] = {"scored_cases": len(usable), "zero_positive_cases": len(rows)-len(usable),
                               "metrics": {field.name: _interval([row["learned"][field.name] for row in usable])
                                           for field in fields(Metrics)}, "comparisons": comparisons}
        return values

    _write_json(output, {"plan_hash": FROZEN_PLAN_HASH, "membership_sha256": digest(membership),
                         "folds": receipt["folds"], "cases": case_results,
                         "projects": {fold["project"]: summarize([case for case in case_results.values()
                                      if case["project"] == fold["project"]]) for fold in frozen["folds"]},
                         "pooled": summarize(list(case_results.values()))})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "rank", "score"))
    parser.add_argument("--config", type=Path)
    parser.add_argument("--membership", type=Path, required=True)
    parser.add_argument("--orders", type=Path)
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    if args.stage == "freeze":
        freeze(read(args.config), args.membership)
    elif args.stage == "rank":
        rank(args.membership, args.orders)
    else:
        score(args.membership, args.orders, args.results)


if __name__ == "__main__":
    main()
