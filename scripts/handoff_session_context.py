#!/usr/bin/env python3
"""Emit chat handoff context for session-start hooks (Cursor, Claude Code, plain)."""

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

import argparse  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

from lib.chat_handoff import read_handoff_for_session  # noqa: E402
from lib.phase_gate import find_repo_root, load_gate  # noqa: E402


def build_context(root: "Path | None" = None) -> "str | None":
    root = root or find_repo_root(ROOT)
    gate = load_gate(root)
    return read_handoff_for_session(root, gate)


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Print handoff context for session hooks")
    parser.add_argument(
        "--format",
        choices=("plain", "cursor-json", "claude-json", "codex-json", "antigravity-json"),
        default="plain",
        help="Output format (default: plain)",
    )
    args = parser.parse_args(argv)

    context = build_context()
    if not context:
        if args.format == "plain":
            return 0
        if args.format == "cursor-json":
            sys.stdout.write("{}")
            return 0
        if args.format == "antigravity-json":
            sys.stdout.write("{}")
            return 0
        sys.stdout.write(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": "",
                    }
                },
                ensure_ascii=False,
            )
        )
        return 0

    if args.format == "plain":
        sys.stdout.write(context)
        return 0

    if args.format == "cursor-json":
        sys.stdout.write(json.dumps({"additional_context": context}, ensure_ascii=False))
        return 0

    if args.format == "antigravity-json":
        sys.stdout.write(
            json.dumps(
                {"injectSteps": [{"systemMessage": {"systemMessage": context}}]},
                ensure_ascii=False,
            )
        )
        return 0

    # claude-json and codex-json share SessionStart additionalContext
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": context,
                }
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
