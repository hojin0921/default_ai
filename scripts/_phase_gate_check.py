#!/usr/bin/env python3
"""Exit 0 if commit allowed, else 1 with message. Used by phase-gate-check.sh / pre-commit."""

import os
import sys

# scripts/ is never on sys.path (also not via PYTHONPATH=scripts): a planted scripts/json.py
# or scripts/_winapi/ cannot shadow any module. Only scripts/lib is loaded, as package `lib`.
# No `from __future__` above: it would be imported first.
_SCRIPTS = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != _SCRIPTS]

import importlib.util  # noqa: E402

_LIB = os.path.join(_SCRIPTS, "lib")
_spec = importlib.util.spec_from_file_location(
    "lib", os.path.join(_LIB, "__init__.py"), submodule_search_locations=[_LIB]
)
sys.modules["lib"] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sys.modules["lib"])

from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

from lib.phase_gate import (  # noqa: E402
    can_commit,
    find_repo_root,
    gate_cli_hint,
    gate_source_warning,
    load_gate,
)


def main() -> int:
    root = find_repo_root(ROOT)
    gate = load_gate(root)
    if can_commit(gate):
        return 0
    if gate.get("_source") == "fail_closed":
        print(gate_source_warning(gate, root), file=sys.stderr)
    print(
        "phase-gate: commit blocked.\n"
        f"  enabled={gate.get('enabled')} plan_approved={gate.get('plan_approved')} "
        f"phase={gate.get('phase')} step={gate.get('step')} allow_commit={gate.get('allow_commit')}\n"
        f"  After Review and the human check: chat pick 통과 (Agent runs {gate_cli_hint()}\n"
        f"  approve-verify, then allow-commit),\n"
        f"  or run that CLI, then git commit yourself.\n"
        f"  Or Small work: {gate_cli_hint()} off",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
