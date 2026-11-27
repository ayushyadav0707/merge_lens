#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

if ! command -v uv >/dev/null 2>&1; then
    printf '%s\n' 'NOT VERIFIED — uv is unavailable'
    exit 1
fi

result=0
uv run --offline --locked python -B -m scripts.verify_all || result=$?
if [ "$result" -gt 1 ]; then
    printf '%s\n' 'NOT VERIFIED — verification could not finish'
fi
exit "$result"
