#!/usr/bin/env python3
"""Codex PreToolUse hook: same phase-gate decision as Cursor / Claude Code.

Usage (.codex/hooks.json):
  python3 -I scripts/codex_hook.py

deny  -> stdout hookSpecificOutput.permissionDecision="deny", exit 0.
allow -> no output, exit 0.
Any error -> stderr + exit 2 (Codex treats that as a block). Fail-closed.
"""

import os
import sys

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
        sys.stdout.write(json.dumps(out))
        sys.stdout.flush()
    return 0


_WATCHDOG_MAX = 7.0


def _watchdog_seconds() -> float:
    try:
        value = float(os.environ.get("PHASE_GATE_HOOK_TIMEOUT", _WATCHDOG_MAX))
    except ValueError:
        value = _WATCHDOG_MAX
    if not value > 0:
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
        signal.alarm(int(seconds) + 1)


def _run() -> int:
    try:
        _start_watchdog()
        return main()
    except BaseException as exc:  # noqa: BLE001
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
