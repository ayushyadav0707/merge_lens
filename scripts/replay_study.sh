#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 3 ]]; then
  echo "Usage: bash scripts/replay_study.sh EVIDENCE_DIR FRESH_OUTPUT_DIR ANALYSIS_PYTHON" >&2
  exit 2
fi
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
evidence="$(realpath "$1")"
output="$(realpath -m "$2")"
python="$(realpath -s "$3")"
mkdir "$output"
export PYTHONPATH="$repo"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$evidence"
mapfile -t archives < results/archives.txt
"$python" -B -m mergelens.report.benchmark --output "$output/checkpoint.json" "${archives[@]}"
cmp results/checkpoint.json "$output/checkpoint.json"
"$python" -B -m scripts.evaluate_learned_ranker freeze \
  --config results/evaluation-config.json --membership "$output/membership.json"
"$python" -B -m scripts.evaluate_learned_ranker rank \
  --membership "$output/membership.json" --orders "$output/orders"
"$python" -B -m scripts.evaluate_learned_ranker score \
  --membership "$output/membership.json" --orders "$output/orders" --results "$output/learned.json"
if [[ -f results/learned.json ]]; then
  "$python" -B - results/learned.json "$output/learned.json" <<'PY'
import json
from pathlib import Path
import sys

def read(path):
    data = json.loads(Path(path).read_bytes())
    data.pop("membership_sha256")
    return data

if read(sys.argv[1]) != read(sys.argv[2]):
    raise SystemExit("Learned ranking or scores differ from the release")
PY
fi
echo "STUDY REPLAY VERIFIED"
