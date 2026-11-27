#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
exec uv run --offline --locked python -m mergelens.bench.toy "$@"
