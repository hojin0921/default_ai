#!/usr/bin/env bash
# Point this repo at .githooks (phase-gate pre-commit).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# python3, else python (Windows Git Bash often has only `python`); neither -> fail closed.
if command -v python3 >/dev/null 2>&1; then PYTHON=python3
elif command -v python >/dev/null 2>&1; then PYTHON=python
else
  echo "install-hooks: python3/python not found on PATH" >&2
  exit 1
fi
exec "$PYTHON" -I "${ROOT}/scripts/install_hooks.py" "$@"
