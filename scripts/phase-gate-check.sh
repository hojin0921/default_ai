#!/usr/bin/env bash
# Shared commit gate check (git pre-commit / manual).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# python3, else python (Windows Git Bash often has only `python`); neither -> fail closed.
if command -v python3 >/dev/null 2>&1; then PYTHON=python3
elif command -v python >/dev/null 2>&1; then PYTHON=python
else
  echo "phase-gate-check: python3/python not found on PATH (commit blocked)" >&2
  exit 1
fi
# -I: ignore PYTHONPATH/user site and keep scripts/ off sys.path.
exec "$PYTHON" -I "${ROOT}/scripts/_phase_gate_check.py"
