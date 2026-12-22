#!/usr/bin/env python3
"""Install git hooks and configure Cursor hooks for the detected Python."""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib.phase_gate import gate_path, load_gate, mirror_path, save_gate  # noqa: E402
from lib.python_exec import python_command_string, resolve_python_argv  # noqa: E402

HOOKS_JSON = ROOT / ".cursor" / "hooks.json"


def _chmod_exec(path: Path) -> None:
    if os.name == "nt":
        return
    try:
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass


def _update_hooks_json(python_cmd: str) -> None:
    if not HOOKS_JSON.is_file():
        return

    def hook_cmd(name: str) -> str:
        return f"{python_cmd} -I scripts/cursor_hook.py {name}"  # -I: no PYTHONPATH/user site

    data = {
        "version": 1,
        "hooks": {
            "sessionStart": [
                {
                    "command": hook_cmd("session_start"),
                    "timeout": 10,
                }
            ],
            "preToolUse": [
                {
                    "command": hook_cmd("protect_gate"),
                    "matcher": "Write|StrReplace|Delete",
                    "failClosed": True,
                    "timeout": 10,
                },
                {
                    "command": hook_cmd("gate_check"),
                    "matcher": "Write|StrReplace|Delete",
                    "failClosed": True,
                    "timeout": 10,
                },
                {
                    "command": hook_cmd("gate_check"),
                    "matcher": "Shell",
                    "failClosed": True,
                    "timeout": 10,
                },
            ],
            "beforeShellExecution": [
                {
                    "command": hook_cmd("gate_check"),
                    "failClosed": True,
                    "timeout": 10,
                }
            ],
        },
    }
    HOOKS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _apply_vscode_explorer_settings() -> None:
    src = ROOT / ".vscode" / "settings.json.project"
    dest = ROOT / ".vscode" / "settings.json"
    if not src.is_file():
        return
    if dest.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    print("Explorer: .vscode/settings.json (AI files hidden in sidebar)")


CLAUDE_PRE_TOOL_MATCHER = "Bash|PowerShell|Monitor|Write|Edit|MultiEdit|NotebookEdit"
# Our hook commands name one of these scripts as a whole path token: at the start, after
# whitespace or a quote, optionally as `$CLAUDE_PROJECT_DIR/...` (a user's
# `~/bin/my_claude_hook.py` or `/other/scripts/claude_hook.py` is not ours).
_CLAUDE_OUR_HOOK_RE = re.compile(
    r"""(?:^|[\s"'])(?:\$\{?CLAUDE_PROJECT_DIR\}?[/\\])?scripts[/\\]"""
    r"""(?:claude_hook|handoff_session_context)\.py(?=$|[\s"';|&])"""
)


def claude_hook_entries(python_cmd: str) -> "dict[str, list[dict]]":
    """Our Claude Code hook entries (SessionStart handoff + PreToolUse phase gate)."""
    handoff_cmd = f"{python_cmd} -I scripts/handoff_session_context.py --format claude-json"
    # `|| exit 2`: python missing (127), file missing, SyntaxError (1) all block the call.
    gate_cmd = f'{python_cmd} -I "$CLAUDE_PROJECT_DIR/scripts/claude_hook.py" || exit 2'
    return {
        "SessionStart": [
            {
                "matcher": "startup|clear|fork",
                "hooks": [{"type": "command", "command": handoff_cmd}],
            }
        ],
        "PreToolUse": [
            {
                "matcher": CLAUDE_PRE_TOOL_MATCHER,
                "hooks": [{"type": "command", "command": gate_cmd, "timeout": 10}],
            }
        ],
    }


def is_our_claude_hook(hook: object) -> bool:
    return isinstance(hook, dict) and bool(
        _CLAUDE_OUR_HOOK_RE.search(str(hook.get("command") or ""))
    )


def _without_our_hooks(entries: object) -> list:
    """Drop our hook objects; keep user hooks (even in the same entry) and drop only
    entries that held nothing but ours."""
    if not isinstance(entries, list):
        return []
    out = []
    for entry in entries:
        hooks = entry.get("hooks") if isinstance(entry, dict) else None
        if not isinstance(hooks, list):
            out.append(entry)
            continue
        kept = [h for h in hooks if not is_our_claude_hook(h)]
        if len(kept) == len(hooks):
            out.append(entry)
        elif kept:
            out.append({**entry, "hooks": kept})
    return out


def merge_claude_settings(data: dict, python_cmd: str) -> dict:
    """Replace only our hook objects; keep other keys, events, and user hooks."""
    merged = dict(data)
    hooks = dict(merged.get("hooks") or {})
    for event, ours in claude_hook_entries(python_cmd).items():
        hooks[event] = _without_our_hooks(hooks.get(event)) + ours
    merged["hooks"] = hooks
    return merged


def _warn_disabled_hooks(root: Path) -> None:
    """`disableAllHooks: true` switches the phase-gate hook off: say so loudly."""
    for name in ("settings.json", "settings.local.json"):
        path = root / ".claude" / name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if isinstance(data, dict) and data.get("disableAllHooks") is True:
            bar = "!" * 72
            sys.stderr.write(
                f"{bar}\nWARNING: .claude/{name} has \"disableAllHooks\": true.\n"
                "Claude Code runs NO hooks: the phase gate and chat handoff are OFF.\n"
                f"Remove that key (a human decision) and start a new session.\n{bar}\n"
            )


def _update_claude_settings(python_cmd: str, root: Path = ROOT) -> "str | None":
    """Merge our hooks into .claude/settings.json. Returns why it was skipped, or None."""
    path = root / ".claude" / "settings.json"
    if not path.parent.is_dir():
        return ".claude/ not found"
    data: dict = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"Warning: {path} unreadable ({exc}); left unchanged. Fix it and rerun install-hooks.")
            return f"{path.name} unreadable"
        if not isinstance(data, dict) or not isinstance(data.get("hooks", {}), dict):
            print(f"Warning: {path} has an unexpected shape; left unchanged.")
            return f"{path.name} has an unexpected shape"
    merged = merge_claude_settings(data, python_cmd)
    text = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
    return None


def _sync_gate_state() -> None:
    """Create gate.json + mirror, migrate a tracked gate.json, or refresh the view.

    Never resets an existing mirror (that would switch the gate off) and never
    rewrites unreadable state (load_gate fails closed until a human runs gate.sh).
    """
    gate = load_gate(ROOT)
    if gate.get("_source") == "fail_closed":
        print("Gate: state unreadable; left as is (fail-closed). Run ./scripts/gate.sh status")
        return
    mirror = mirror_path(ROOT)
    missing_view = not gate_path(ROOT).is_file()
    missing_mirror = mirror is not None and not mirror.is_file()
    if missing_view or missing_mirror or gate.get("_source") == "mirror":
        save_gate(gate, ROOT)
        print(f"Gate: synced .cursor/gate.json and mirror ({mirror or 'no git: file only'})")


def main() -> int:
    os.chdir(ROOT)
    py_argv = resolve_python_argv()
    python_cmd = python_command_string()

    subprocess.run(["git", "config", "core.hooksPath", ".githooks"], check=True)

    executables = [
        ROOT / ".githooks" / "pre-commit",
        ROOT / ".githooks" / "pre-merge-commit",
        ROOT / "scripts" / "gate.sh",
        ROOT / "scripts" / "phase-gate-check.sh",
        ROOT / "scripts" / "install-hooks.sh",
        ROOT / "scripts" / "new-project.sh",
        ROOT / "scripts" / "_gate_cli.py",
        ROOT / "scripts" / "cursor_hook.py",
        ROOT / "scripts" / "claude_hook.py",
        ROOT / "scripts" / "install_hooks.py",
        ROOT / "scripts" / "new_project.py",
        ROOT / ".cursor" / "hooks" / "gate-check.sh",
        ROOT / ".cursor" / "hooks" / "protect-gate.sh",
        ROOT / ".cursor" / "hooks" / "gate_check.py",
        ROOT / ".cursor" / "hooks" / "protect_gate.py",
        ROOT / ".cursor" / "hooks" / "session_start.py",
        ROOT / "scripts" / "handoff_session_context.py",
    ]
    for path in executables:
        if path.is_file():
            _chmod_exec(path)

    _sync_gate_state()
    _update_hooks_json(python_cmd)
    claude_skipped = _update_claude_settings(python_cmd)
    _warn_disabled_hooks(ROOT)
    _apply_vscode_explorer_settings()

    print("Installed: core.hooksPath=.githooks")
    print(f"Python for hooks: {python_cmd}")
    if claude_skipped:
        print("Chat handoff: Cursor sessionStart only")
        print(
            f"Phase gate hooks: Cursor preToolUse only. FAILED to install Claude Code hooks "
            f"({claude_skipped}): Claude Code tool calls are NOT gated."
        )
    else:
        print("Chat handoff: Cursor sessionStart + Claude Code SessionStart (.claude/settings.json)")
        print("Phase gate hooks: Cursor preToolUse + Claude Code PreToolUse (start a new Claude Code session)")
    print("Phase gate CLI:")
    if os.name == "nt":
        print(r"  .\scripts\gate.cmd status")
        print(f"  {python_cmd} scripts/_gate_cli.py status")
    else:
        print("  ./scripts/gate.sh status")
    proc = subprocess.run(["git", "config", "--get", "core.hooksPath"], capture_output=True, text=True)
    if proc.stdout.strip():
        print(proc.stdout.strip())
    # No .claude/ at all: a Cursor-only project, not an error. A broken settings file is.
    return 1 if claude_skipped and claude_skipped != ".claude/ not found" else 0


if __name__ == "__main__":
    raise SystemExit(main())
