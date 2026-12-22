#!/usr/bin/env python3
"""Claude Code PreToolUse hook: same phase-gate decision as the Cursor gate_check hook.

Usage (.claude/settings.json, written by install-hooks):
  python3 -I "$CLAUDE_PROJECT_DIR/scripts/claude_hook.py" || exit 2

deny  -> stdout hookSpecificOutput.permissionDecision="deny", exit 0.
allow -> no output, exit 0 (never "allow": that would skip Claude Code's permission prompt).
Any error (lib missing, bad stdin, crash) -> stderr + exit 2, which Claude Code treats as a
block. Fail-closed even when the gate is off; the format conversion lives here so it does
not depend on scripts/lib.
A watchdog also exits 2 after 7 s (before Claude Code's 10 s hook timeout, which would let
the call through); SIGALRM (POSIX) kills the process if Python itself is stuck.
"""

import os
import sys

# scripts/ is never on sys.path (also not via PYTHONPATH=scripts): a planted scripts/json.py
# or scripts/_winapi/ cannot shadow any module. Only scripts/lib is loaded, as package `lib`.
# No `from __future__` above: it would be imported first.
_SCRIPTS = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != _SCRIPTS]


def _load_lib() -> None:
    import importlib.util

    lib_dir = os.path.join(_SCRIPTS, "lib")
    spec = importlib.util.spec_from_file_location(
        "lib", os.path.join(lib_dir, "__init__.py"), submodule_search_locations=[lib_dir]
    )
    if spec is None or spec.loader is None:
        raise ImportError("scripts/lib not found")
    module = importlib.util.module_from_spec(spec)
    sys.modules["lib"] = module
    spec.loader.exec_module(module)


def main() -> int:
    _load_lib()
    import json
    from pathlib import Path

    from lib.gate_hook import decide_pre_tool
    from lib.phase_gate import find_repo_root

    # UTF-8 bytes (not the locale codec, e.g. cp1252 on Windows); empty/bad JSON -> exit 2.
    payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("hook payload is not a JSON object")
    reason = decide_pre_tool(payload, find_repo_root(Path(_SCRIPTS).parent))
    if reason:
        out = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
        sys.stdout.write(json.dumps(out))  # ASCII-only: safe on any console codec
        sys.stdout.flush()
    return 0


# Seconds before the watchdog denies. PHASE_GATE_HOOK_TIMEOUT may only lower it (tests).
_WATCHDOG_MAX = 7.0


def _watchdog_seconds() -> float:
    try:
        value = float(os.environ.get("PHASE_GATE_HOOK_TIMEOUT", _WATCHDOG_MAX))
    except ValueError:
        value = _WATCHDOG_MAX
    if not value > 0:  # also NaN
        value = _WATCHDOG_MAX
    return min(value, _WATCHDOG_MAX)


def _start_watchdog() -> None:
    import threading

    seconds = _watchdog_seconds()

    def fire() -> None:
        try:
            sys.stderr.write("phase-gate hook timed out; blocked (fail-closed)\n")
            sys.stderr.flush()
        finally:
            os._exit(2)

    timer = threading.Timer(seconds, fire)
    timer.daemon = True
    timer.start()
    import signal

    if hasattr(signal, "alarm"):
        # Backstop when the timer thread cannot run (a C call holding the GIL): the default
        # SIGALRM action kills the process; `|| exit 2` in the settings command turns that
        # non-zero status into 2.
        signal.alarm(int(seconds) + 1)


def _run() -> int:
    try:
        _start_watchdog()
        return main()
    except BaseException as exc:  # noqa: BLE001 - fail closed on anything, incl. SystemExit
        try:
            sys.stderr.write(
                f"phase-gate hook error: {type(exc).__name__}; "
                "run ./scripts/gate.sh status (Windows: .\\scripts\\gate.cmd status)\n"
            )
            sys.stderr.flush()
        except BaseException:  # noqa: BLE001
            pass
        return 2


if __name__ == "__main__":
    raise SystemExit(_run())
