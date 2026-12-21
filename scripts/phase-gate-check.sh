#!/usr/bin/env bash
# Shared commit gate check (git pre-commit / manual).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# -I: ignore PYTHONPATH/user site and keep scripts/ off sys.path.
exec python3 -I "${ROOT}/scripts/_phase_gate_check.py"
