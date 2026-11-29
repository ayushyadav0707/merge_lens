#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

export UV_OFFLINE=1 UV_NO_INDEX=1 UV_NO_PYTHON_DOWNLOADS=1
export UV_FIND_LINKS=.uv-cache/typer-wheelhouse-0.27.0
export UV_CACHE_DIR="${UV_CACHE_DIR:-$PWD/.uv-cache/uv}"

benchmark=$(bash scripts/run_toy_benchmark.sh)
printf '%s\n' "$benchmark"
run_dir=${benchmark#TOY DATA results written to }
run_id=${run_dir##*/}
cache="$PWD/tests/fixtures/.pytest_cache"
if [[ "$run_dir" != "$cache/toy-runs/$run_id" || ! "$run_id" =~ ^[0-9a-f]{32}$ || ! -f "$run_dir/run.jsonl" ]]; then
    printf '%s\n' 'Demo expected a completed TOY DATA run.' >&2
    exit 1
fi

case_dir="$run_dir/toy-01"
demo_dir="$cache/toy-demos/$run_id"
mkdir -p -- "$cache/toy-demos"
mkdir -- "$demo_dir"
rank=(
    uv run --offline --locked mergelens rank
    --repo "$case_dir/git" --base HEAD --head 'HEAD^' --ranker coverage-based --format text
)
"${rank[@]}" > "$demo_dir/rank-first.txt"
"${rank[@]}" > "$demo_dir/rank-second.txt"
if ! diff -u -- "$demo_dir/rank-first.txt" "$demo_dir/rank-second.txt" > "$demo_dir/rank.diff"; then
    printf 'Ranking comparison failed. See %s\n' "$demo_dir/rank.diff" >&2
    exit 1
fi

report_dir=$(uv run --offline --locked mergelens report --run-id "$run_id")
printf 'TOY DATA demo completed. Rank outputs match.\n'
printf '  %s\n' \
    "$run_dir/invocation.json" "$run_dir/run.jsonl" "$run_dir/cases.jsonl" \
    "$run_dir/results.csv" "$run_dir/REPORT.md" "$run_dir/report.json" \
    "$demo_dir/rank-first.txt" "$demo_dir/rank-second.txt" "$demo_dir/rank.diff" \
    "$report_dir/REPORT.md" "$report_dir/report.json"
printf 'Per-case test, coverage, ranking, and sandbox artifacts are under %s\n' "$run_dir"
