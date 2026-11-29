"""Build a synthetic mutation corpus using only fixed-state evidence for ranking."""

import argparse
import hashlib
import json
import shutil
import subprocess
from collections import defaultdict
from dataclasses import asdict, replace
from pathlib import Path

from mergelens.analysis import _describe_change, _python_trees
from mergelens.analysis.revisions import revision_files, verify_snapshot
from mergelens.bench.case import _CaseRunner, _write_json
from mergelens.bench.collection import CollectionError, collect_fixed, collect_observations
from mergelens.bench.labelling import calibrate, classify
from mergelens.bench.plan import frozen_cutoffs
from mergelens.evalkit import mean_metrics, score_order
from mergelens.features import RankingTest, extract_feature
from mergelens.mutation import select_branch_mutants
from mergelens.rankers import ChangedFileRanker, CoverageRanker, RandomRanker
from mergelens.rankers.learned import FixedSignals
from mergelens.runner import SandboxError, SandboxRunner


def run_mutations(config: dict, output: Path, limit: int) -> None:
    source = Path(config["source"]).resolve(strict=True)
    repo = Path(config["repository"]).resolve(strict=True)
    if output.resolve().is_relative_to(source):
        raise ValueError("Mutation output must be separate from source")
    links = frozenset(config.get("documentation_symlinks", ()))
    if any(not path.startswith("docs/") or not path.endswith((".rst", ".md")) for path in links):
        raise ValueError("Only tracked documentation links may be declared")
    objects = revision_files(repo, config["revision"], allowed_symlinks=links)
    verify_snapshot(source, objects)
    git = ["git", f"--git-dir={repo}", "show", "-s", "--format=%cI", config["revision"]]
    timestamp = subprocess.check_output(git, text=True, timeout=15).strip()
    if timestamp != config["timestamp"]:
        raise ValueError("Source timestamp differs from the pinned revision")
    modules = tuple(config["suite_modules"])
    mutation_paths = sorted(set(config["mutation_modules"]))
    if not modules or not mutation_paths or any(
        path not in objects or objects[path][0] is None or not path.endswith(".py")
        or any(part in {"test", "tests"} for part in Path(path).parts) for path in mutation_paths
    ):
        raise ValueError("Pin existing Python production modules and test modules")
    output.mkdir()
    timed = _CaseRunner(SandboxRunner(), config["image"])
    observations = output / "control"
    runs = [collect_observations(timed, source, observations / f"baseline-{index}", modules=modules)
            for index in range(1, 4)]
    fixed = collect_fixed(timed, source, observations, include_paths=tuple(mutation_paths), modules=modules)
    baseline = classify(output.name, runs, source, source)
    records = tuple(row for row in calibrate(baseline, fixed.observations) if row.stable)
    if not records:
        raise ValueError("Synthetic source has no stable preexisting tests")
    test_ids = tuple(row.test_id for row in records)
    durations = {row.test_id: row.duration_s for row in records}
    covered = defaultdict(set)
    for test in test_ids:
        for path, lines in fixed.lines[test].items():
            covered[path].update(lines)
    sources = {path: (source / path).read_bytes() for path in mutation_paths}
    mutants = select_branch_mutants(sources, covered, seed=417, limit=limit)
    if not mutants:
        raise ValueError("No covered branches in the pinned production modules")
    trees = _python_trees(source, frozenset(config.get("analysis_fixtures", ())))
    attempts = []
    for number, mutant in enumerate(mutants, start=1):
        case_id = f"{output.name}-{number:03}"
        case = output / case_id
        case.mkdir()
        checkout = case / "checkout"
        shutil.copytree(source, checkout, symlinks=True)
        (checkout / mutant.module).write_bytes(mutant.content)
        change = _describe_change({mutant.module: frozenset({mutant.line})}, trees)
        tests = [RankingTest(replace(row, case_id=case_id), fixed.lines[row.test_id]) for row in records]
        signals = [FixedSignals.from_feature(extract_feature(change, test, "M"),
                                             duration_s=test.record.duration_s) for test in tests]
        rng = RandomRanker(417 + number)
        changed = ChangedFileRanker().rank(change, tests)
        coverage = sorted(CoverageRanker().rank(change, tests), key=lambda row: (-row[1], row[0]))
        permutations = rng.shuffles(tests)
        ranking = {"data": "SYNTHETIC", "setting": "M", "rows": [asdict(signal) for signal in signals],
                   "random": permutations, "changed-file": changed, "coverage-based": coverage}
        rankfile = case / "fixed-ranking.json"
        _write_json(rankfile, ranking)
        digest = hashlib.sha256(rankfile.read_bytes()).hexdigest()
        attempt = {"data": "SYNTHETIC", "setting": "M", "case_id": case_id, "module": mutant.module,
                   "line": mutant.line, "mutant_sha256": hashlib.sha256(mutant.content).hexdigest(),
                   "ranking_sha256": digest, "status": "invalid"}
        try:
            result = collect_observations(timed, checkout, case / "observations", tests=test_ids)
            phases = json.loads((case / "observations/tests.json").read_bytes())["reports"]
            failed = {test for test, rows in phases.items()
                      if any(phase == "call" and status == "failed" for phase, status, _ in rows)}
            any_failure = {test for test, row in result.items() if row.outcome == "fail"}
            noncall_failure = any(
                phase != "call" and status == "failed" for rows in phases.values() for phase, status, _ in rows
            )
            if failed != any_failure or noncall_failure or any(row.outcome == "incomplete" for row in result.values()):
                raise CollectionError("suite unstable", "Mutation produced a non-call failure or incomplete test")
            if hashlib.sha256(rankfile.read_bytes()).hexdigest() != digest:
                raise ValueError("Fixed ranking changed during observation")
            labels = {test: test in failed for test in test_ids}
            attempt.update(status="killed" if failed else "survived", positives=len(failed))
            _write_json(case / "labels.json", {"data": "SYNTHETIC", "setting": "M", "labels": labels})
            if failed:
                prefix, budget = frozen_cutoffs(durations)
                score = lambda order: score_order(order, labels, durations, k=prefix, budget_s=budget)
                raw_metrics = {
                    "random": mean_metrics(score(order) for order in permutations),
                    "changed-file": score(tuple(row[0] for row in changed)),
                    "coverage-based": score(tuple(row[0] for row in coverage)),
                }
                attempt["metrics"] = {name: {**asdict(metrics), "apfd": float(metrics.apfd),
                                             "apfd_exact": str(metrics.apfd)}
                                      for name, metrics in raw_metrics.items()}
        except (CollectionError, SandboxError) as error:
            attempt["details"] = str(error)
        _write_json(case / "attempt.json", attempt)
        attempts.append(attempt)
        print(case_id, mutant.module, mutant.line, attempt["status"], flush=True)
    _write_json(output / "corpus.json", {
        "data": "SYNTHETIC", "setting": "M", "project": config["project"], "revision": config["revision"],
        "timestamp": config["timestamp"], "image": config["image"], "lock_sha256": config["lock_sha256"],
        "seed": 417, "suite_modules": modules, "mutation_modules": mutation_paths, "attempts": attempts,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=16)
    args = parser.parse_args()
    run_mutations(json.loads(args.config.read_bytes()), args.output, args.limit)


if __name__ == "__main__":
    main()
