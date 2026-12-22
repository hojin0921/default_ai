#!/usr/bin/env bash
# Copy this template into a new project folder, then git init + hooks + gate status.
# Usage:
#   ./scripts/new-project.sh                          # prompts for path
#   ./scripts/new-project.sh /path/to/my-new-project  # non-interactive
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# python3, else python (Windows Git Bash often has only `python`); neither -> fail closed.
if command -v python3 >/dev/null 2>&1; then PYTHON=python3
elif command -v python >/dev/null 2>&1; then PYTHON=python
else
  echo "new-project: python3/python not found on PATH" >&2
  exit 1
fi
exec "$PYTHON" -I "${ROOT}/scripts/new_project.py" "$@"
