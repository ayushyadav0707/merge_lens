import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "1" * 32


@pytest.mark.parametrize("rankings_match", [True, False], ids=["repeatable", "changed"])
def test_demo_runs_benchmark_rank_comparison_and_report_offline(tmp_path, rankings_match):
    checkout = tmp_path / "demo checkout"
    scripts = checkout / "scripts"
    scripts.mkdir(parents=True)
    for name in ("demo.sh", "run_toy_benchmark.sh"):
        candidate = ROOT / "scripts" / name
        assert candidate.is_file(), f"missing {name}"
        shutil.copyfile(candidate, scripts / name)

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    uv = bin_dir / "uv"
    uv.write_text(
        f"#!{sys.executable}\n"
        + """
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
assert args[:3] == ["run", "--offline", "--locked"]
assert os.environ["UV_OFFLINE"] == "1"
assert os.environ["UV_NO_PYTHON_DOWNLOADS"] == "1"
args = args[3:]
with Path("demo-calls.jsonl").open("a") as history:
    history.write(json.dumps(args) + "\\n")

run_id = "1" * 32
cache = Path.cwd() / "tests" / "fixtures" / ".pytest_cache"
run = cache / "toy-runs" / run_id
if args == ["python", "-m", "mergelens.bench.toy"]:
    (run / "toy-01" / "git").mkdir(parents=True)
    (run / "run.jsonl").touch()
    print(f"TOY DATA results written to {run}")
elif args[:2] == ["mergelens", "rank"]:
    assert Path(args[args.index("--repo") + 1]) == run / "toy-01" / "git"
    assert args[args.index("--base") + 1] == "HEAD"
    assert args[args.index("--head") + 1] == "HEAD^"
    rank_seen = Path("rank-seen")
    print("alternative ranking" if rank_seen.exists() and os.getenv("CHANGE_RANKING") else "example ranking")
    rank_seen.touch()
else:
    assert args == ["mergelens", "report", "--run-id", run_id]
    report = cache / "toy-reports" / ("2" * 32)
    report.mkdir(parents=True)
    (report / "REPORT.md").touch()
    (report / "report.json").touch()
    print(report)
""",
        encoding="utf-8",
    )
    uv.chmod(0o755)
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    env.pop("CHANGE_RANKING", None)
    if not rankings_match:
        env["CHANGE_RANKING"] = "1"

    result = subprocess.run(
        ["bash", str(scripts / "demo.sh")], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=10,
    )
    calls = [json.loads(line)[:2] for line in (checkout / "demo-calls.jsonl").read_text().splitlines()]
    assert calls[:3] == [["python", "-m"], ["mergelens", "rank"], ["mergelens", "rank"]]
    demo = checkout / "tests" / "fixtures" / ".pytest_cache" / "toy-demos" / RUN_ID
    assert (demo / "rank-first.txt").read_text() == "example ranking\n"
    assert (demo / "rank-second.txt").is_file()
    diff = (demo / "rank.diff").read_text()
    if rankings_match:
        assert result.returncode == 0, result.stderr
        assert calls[3:] == [["mergelens", "report"]]
        assert diff == ""
        assert "REPORT.md" in result.stdout and "report.json" in result.stdout
    else:
        assert result.returncode == 1
        assert len(calls) == 3
        assert "+alternative ranking" in diff and "rank.diff" in result.stderr
