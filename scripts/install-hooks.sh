#!/usr/bin/env bash
# Point this repo at .githooks (phase-gate pre-commit).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

exec python3 -I "${ROOT}/scripts/install_hooks.py" "$@"
