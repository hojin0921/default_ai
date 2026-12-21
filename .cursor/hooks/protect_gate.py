#!/usr/bin/env python3
"""Cursor hook: block Agent writes to .cursor/gate.json and its mirror (.git/phase-gate.json)."""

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

import json  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

from lib.phase_gate import (  # noqa: E402
    allow,
    deny,
    emit,
    extract_tool_path,
    find_repo_root,
    is_gate_file,
    read_stdin_json,
)


def main() -> None:
    payload = read_stdin_json()
    tool_input = payload.get("tool_input") or {}
    if isinstance(tool_input, str):
        try:
            tool_input = json.loads(tool_input)
        except json.JSONDecodeError:
            tool_input = {}

    path = extract_tool_path(tool_input)
    root = find_repo_root(ROOT)

    if path and is_gate_file(path, root):
        emit(
            deny(
                "phase-gate: Agent cannot modify .cursor/gate.json or its mirror "
                "(.git/phase-gate.json) directly. "
                "After an explicit human chat choice, run ./scripts/gate.sh "
                "(approve-plan|advance|allow-commit|…), or ask the human to."
            )
        )
        return

    emit(allow())


if __name__ == "__main__":
    main()
