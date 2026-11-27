#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

if ! python3 -B -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    printf '%s\n' 'NOT READY — Python 3.10 or newer is required to run preflight'
    exit 1
fi

exec python3 -B -m scripts.preflight
