#!/usr/bin/env python3
"""Cursor sessionStart hook: inject chat handoff context into new Composer sessions."""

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
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

from lib.phase_gate import emit  # noqa: E402
from lib.python_exec import resolve_python_argv  # noqa: E402


def main() -> None:
    py = resolve_python_argv()
    proc = subprocess.run(
        [*py, "-I", str(ROOT / "scripts" / "handoff_session_context.py"), "--format", "cursor-json"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        emit({})
        return
    raw = proc.stdout.strip()
    if not raw or raw == "{}":
        emit({})
        return
    emit(json.loads(raw))


if __name__ == "__main__":
    main()
