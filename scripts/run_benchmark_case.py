"""Run and report one staged real case under the frozen analysis plan."""

import argparse
import json
import subprocess
from pathlib import Path

from mergelens.bench.case import StagedCase
from mergelens.bench.pilot import run_staged_benchmark
from mergelens.bench.records import unique_json_object
from mergelens.bench.reproduce import CaseIdentity, git_environment
from mergelens.report.case import write_case_report
from mergelens.runner import SandboxError, SandboxRunner


ROOT = Path(__file__).resolve().parents[1]


def _object(contents: bytes) -> dict:
    data = json.loads(contents, object_pairs_hook=unique_json_object)
    if not isinstance(data, dict):
        raise ValueError("Expected an object in the case input")
    return data


def _paths(values: object) -> tuple[str, ...]:
    if not isinstance(values, list) or any(not isinstance(value, str) or not value for value in values):
        raise ValueError("Expected an array of nonempty path or node strings")
    return tuple(values)


def read_case_inputs(config: Path, output: Path) -> tuple[StagedCase, Path]:
    config = config.resolve(strict=True)
    payload = _object(config.read_bytes())
    identity = CaseIdentity(**payload.pop("identity"))
    paths = {}
    for name in ("repository", "fixed", "buggy_reference", "patch", "lockfile"):
        value = payload.pop(name)
        if not isinstance(value, str) or not value:
            raise ValueError(f"Expected a path for {name}")
        paths[name] = (config.parent / value).resolve()
    lockfile = paths.pop("lockfile")
    for name in ("required_test_files", "suite_modules", "preserve_test_files", "analysis_fixtures",
                 "documentation_symlinks"):
        if name in payload:
            payload[name] = _paths(payload[name])
    if "preserve_test_data" in payload:
        data = payload["preserve_test_data"]
        if not isinstance(data, dict):
            raise ValueError("Expected a test-data map from paths to consuming nodes")
        payload["preserve_test_data"] = tuple((path, _paths(nodes)) for path, nodes in data.items())
    if type(payload.get("coverage_for_changed_python", False)) is not bool:
        raise ValueError("Expected a boolean for coverage_for_changed_python")
    return StagedCase(identity=identity, directory=output, **paths, **payload), lockfile


def _assert_new_case(identity: CaseIdentity) -> None:
    gate = _object((ROOT / "reports/gate-2026-11-29/attempts.json").read_bytes())
    pilot = _object((ROOT / "reports/black-1493/report.json").read_bytes())
    previous = [row["case"] for row in gate["attempts"]] + [pilot["case"]]
    if any(
        identity.case_id == case["case_id"]
        or (identity.fixed_commit, identity.buggy_commit) == (case["fixed_commit"], case["buggy_commit"])
        for case in previous
    ):
        raise ValueError("The case has prior gate or pilot evidence and cannot enter the confirmatory cohort")


def _assert_pinned_suite(case: StagedCase) -> None:
    if not case.suite_modules:
        return
    queue = _object((ROOT / "reports/post-gate-2026-11-29/queue.json").read_bytes())
    identity = case.identity
    for project in queue["projects"]:
        if (project["project"], project["source_revision"]) != (identity.project, identity.source_revision):
            continue
        for entry in project["cases"]:
            if identity.case_id != f"{identity.project}-{entry['issue']}":
                continue
            fix = {"fixed_commit": identity.fixed_commit, "fix_parents": [identity.buggy_commit]}
            if entry.get("fixes") == [fix] and list(case.suite_modules) == entry.get("publisher_pytest_modules"):
                return
    raise ValueError("Suite modules must match the publisher-pinned test scope for this case")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="JSON with source pins, image, lock and case paths")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", required=True, type=Path, help="New case archive directory")
    parser.add_argument("--report", required=True, type=Path, help="New exported report directory")
    args = parser.parse_args()
    try:
        case, lockfile = read_case_inputs(args.config, args.output)
        _assert_new_case(case.identity)
        _assert_pinned_suite(case)
        case_directory, report_directory = args.output.resolve(), args.report.resolve()
        if args.report.exists() or args.report.is_symlink() or (
            case_directory.is_relative_to(report_directory) or report_directory.is_relative_to(case_directory)
        ):
            raise ValueError("Expected fresh, disjoint archive and report directories")
        git = ["git", "-C", str(ROOT)]
        env = git_environment()
        if subprocess.check_output([*git, "status", "--porcelain", "--", "mergelens", "scripts"],
                                   env=env, timeout=30):
            raise ValueError("Commit the benchmark source before recording a run")
        revision = subprocess.check_output([*git, "rev-parse", "HEAD"], env=env, text=True, timeout=30).strip()
        outcome = run_staged_benchmark(
            SandboxRunner(), case, run_id=args.run_id, revision=revision,
            lockfile=lockfile, planfile=ROOT / "docs/analysis-plan.md",
        )
        write_case_report(case.directory, args.report)
        print(json.dumps({"run_id": args.run_id, "case_id": case.identity.case_id,
                          "revision": revision, "status": "excluded" if outcome.exclusion else "accepted",
                          "exclusion": outcome.exclusion, "labels": outcome.label_counts,
                          "report": str(args.report)}, sort_keys=True))
    except (KeyError, TypeError, ValueError, OSError, SandboxError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
