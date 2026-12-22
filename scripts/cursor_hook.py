#!/usr/bin/env python3
"""Cursor hooks entry point (cross-platform). Usage: python scripts/cursor_hook.py <hook_name>"""

import os
import sys

# scripts/ is never on sys.path (also not via PYTHONPATH=scripts): a planted scripts/json.py
# or scripts/_winapi/ cannot shadow any module. Only scripts/lib is loaded, as package `lib`.
# No `from __future__` above: it would be imported first.
_SCRIPTS = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != _SCRIPTS]

# Gate hooks must answer before Cursor's 10 s timeout. After 7 s (PHASE_GATE_HOOK_TIMEOUT may
# only lower it) print a deny and exit 0; SIGALRM kills a stuck interpreter (non-zero exit,
# which failClosed treats as deny). Started before scripts/lib is loaded, without it.
_WATCHDOG_MAX = 7.0
_GATE_HOOKS = ("gate_check", "protect_gate")


def _watchdog_seconds() -> float:
    try:
        value = float(os.environ.get("PHASE_GATE_HOOK_TIMEOUT", _WATCHDOG_MAX))
    except ValueError:
        value = _WATCHDOG_MAX
    if not value > 0:  # also NaN
        value = _WATCHDOG_MAX
    return min(value, _WATCHDOG_MAX)


def _start_watchdog() -> None:
    import signal
    import threading

    seconds = _watchdog_seconds()

    def fire() -> None:
        try:
            msg = "phase-gate hook timed out; blocked (fail-closed)"
            sys.stdout.write(
                '{"permission": "deny", "user_message": "%s", "agent_message": "%s"}' % (msg, msg)
            )
            sys.stdout.flush()
        finally:
            os._exit(0)

    timer = threading.Timer(seconds, fire)
    timer.daemon = True
    timer.start()
    if hasattr(signal, "alarm"):
        signal.alarm(int(seconds) + 1)


if sys.argv[1:2] and sys.argv[1] in _GATE_HOOKS:
    _start_watchdog()

import importlib.util  # noqa: E402

_LIB = os.path.join(_SCRIPTS, "lib")
_spec = importlib.util.spec_from_file_location(
    "lib", os.path.join(_LIB, "__init__.py"), submodule_search_locations=[_LIB]
)
sys.modules["lib"] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sys.modules["lib"])

import runpy  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VALID_HOOKS = frozenset({"gate_check", "protect_gate", "session_start"})


def main(argv: "list[str]") -> int:
    if len(argv) != 1 or argv[0] not in VALID_HOOKS:
        print(
            f"usage: cursor_hook.py <{'|'.join(sorted(VALID_HOOKS))}>",
            file=sys.stderr,
        )
        return 1
    hook = argv[0]
    script = ROOT / ".cursor" / "hooks" / f"{hook}.py"
    if not script.is_file():
        print(f"missing hook script: {script}", file=sys.stderr)
        return 1
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
