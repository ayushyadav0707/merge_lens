import json
import sys
from pathlib import Path
from statistics import fmean
from mergelens.evalkit import bootstrap_mean

root = Path.cwd()
base = root / "reports/gate-2026-11-29"
ledger = json.loads((base / "attempts.json").read_bytes())
curves = {}
by_project = {}
for attempt in ledger["attempts"]:
    manifest = attempt["case"]
    if manifest["status"] != "accepted":
        continue
    run = root / attempt["raw_archive"]
    archived = json.loads((run / "labels.json").read_bytes())
    report = json.loads((base / attempt["report"]).with_name("report.json").read_bytes())
    assert archived["B"] == report["settings"]["B"]["labels"]
    assert not any(archived["A"].values())
    labels = archived["B"]
    positives = sum(labels.values())
    assert positives > 0
    rankers = report["settings"]["B"]["rankers"]
    random = json.loads((run / "ordering/B/random-orders.json").read_bytes())
    assert len(random) == rankers["random"]["sample_count"] == 1000
    orders = {name: [r["ranking"]["ordered_test_ids"]] for name, r in rankers.items()}
    assert random[0] == orders["random"][0]
    orders["random"] = random
    assert all(len(order) == len(labels) and set(order) == set(labels)
               for rows in orders.values() for order in rows)
    measurements = {}
    for name, rows in orders.items():
        points = {}
        for percent in (0, 10, 25, 50, 75, 100):
            k = (percent * len(labels) + 99) // 100
            points[percent] = fmean(sum(labels[test] for test in order[:k]) / positives for order in rows)
        measurements[name] = points
    by_project.setdefault(manifest["project"], []).append((attempt["run_id"], measurements))
    print(attempt["run_id"], f'{attempt["cost"]["case_elapsed_s"]:.2f}', attempt["cost"]["artifact_bytes"])
all_cases = [item for group in by_project.values() for item in group]
assert len(all_cases) == 10 and all(len(group) == 5 for group in by_project.values())
for project, rows in (*by_project.items(), ("pooled", all_cases)):
    curves[project] = {
        "run_ids": [run for run, _ in rows],
        "rankers": {
            ranker: {pct: vars(bootstrap_mean([case[ranker][pct] for _, case in rows], seed=953))
                     for pct in (0, 10, 25, 50, 75, 100)}
            for ranker in ("random", "changed-file", "coverage-based")
        },
    }
out = {"data": "REAL DATA", "setting": "B", "purpose": "descriptive gate evidence",
       "prefix": "ceil(n * fraction)", "case_bootstrap_seed": 953, "curves": curves}
with Path(sys.argv[1]).open("x", encoding="utf-8") as output:
    json.dump(out, output, indent=2)
    output.write("\n")
for name, pts in curves["pooled"]["rankers"].items():
    print(name, *(f'{pts[p]["mean"]:.3f} [{pts[p]["low"]:.3f}, {pts[p]["high"]:.3f}]' for p in (10,25,50)))