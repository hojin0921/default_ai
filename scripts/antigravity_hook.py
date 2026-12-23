#!/usr/bin/env python3
"""Antigravity PreToolUse hook: same phase-gate decision as the other hosts.

Usage (.agents/hooks.json):
  python3 -I scripts/antigravity_hook.py

Workspace hooks fail OPEN on crash / non-zero exit, so this adapter always exits 0
and prints {"decision":"deny","reason":"..."} on deny or internal error.
Allow -> {"decision":"allow"} (Antigravity requires JSON stdout).
"""

import os
import sys

_SCRIPTS = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != _SCRIPTS]


def _emit(decision: str, reason: str | None = None) -> None:
    import json

    out: dict = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    sys.stdout.flush()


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


def main() -> None:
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
        _emit("deny", reason)
    else:
        _emit("allow")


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
            _emit("deny", "phase-gate hook timed out; blocked (fail-closed)")
        finally:
            os._exit(0)

    timer = threading.Timer(seconds, fire)
    timer.daemon = True
    timer.start()


def _run() -> int:
    try:
        _start_watchdog()
        main()
        return 0
    except BaseException as exc:  # noqa: BLE001 - fail closed: deny + exit 0
        try:
            _emit(
                "deny",
                f"phase-gate hook error: {type(exc).__name__}; "
                "run ./scripts/gate.sh status (Windows: .\\scripts\\gate.cmd status)",
            )
        except BaseException:  # noqa: BLE001
            try:
                sys.stdout.write('{"decision":"deny","reason":"phase-gate hook error"}')
                sys.stdout.flush()
            except BaseException:  # noqa: BLE001
                pass
        return 0


if __name__ == "__main__":
    raise SystemExit(_run())
