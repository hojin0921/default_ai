#!/usr/bin/env python3
"""Cursor hook: gate code writes, git commit, gate.json/mirror edits, and gate tooling edits."""

import os
import sys

# scripts/ is never on sys.path (also not via PYTHONPATH=scripts): a planted scripts/json.py
# or scripts/_winapi/ cannot shadow any module. Only scripts/lib is loaded, as package `lib`.
# No `from __future__` above: it would be imported first.
_SCRIPTS = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != _SCRIPTS]

import importlib.util  # noqa: E402

_LIB = os.path.join(_SCRIPTS, "lib")
_spec = importlib.util.spec_from_file_location(
    "lib", os.path.join(_LIB, "__init__.py"), submodule_search_locations=[_LIB]
)
sys.modules["lib"] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sys.modules["lib"])

from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

from lib.gate_hook import decide_pre_tool  # noqa: E402
from lib.phase_gate import allow, deny, emit, find_repo_root, read_stdin_json  # noqa: E402


def main() -> None:
    # Decision logic is shared with the Claude Code hook (scripts/lib/gate_hook.py).
    reason = decide_pre_tool(read_stdin_json(), find_repo_root(ROOT))
    emit(deny(reason) if reason else allow())


if __name__ == "__main__":
    main()
