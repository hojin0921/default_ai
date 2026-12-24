#!/usr/bin/env python3
"""Install git hooks and configure Cursor hooks for the detected Python."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from lib.phase_gate import (  # noqa: E402
    GIT_HOOK_MARK,
    commit_hook_problem,
    gate_path,
    load_gate,
    mirror_path,
    save_gate,
)
from lib.python_exec import python_command_string  # noqa: E402
from lib.safe_path import escape_reason  # noqa: E402

HOOKS_JSON = ROOT / ".cursor" / "hooks.json"


def _escape(path: Path, root: Path = ROOT) -> "str | None":
    """'<rel>: symlink' when a write/chmod of `path` could leave `root`, else None."""
    kind = escape_reason(root, path)
    return None if kind is None else f"{path.relative_to(root).as_posix()}: {kind}"


def _chmod_exec(path: Path) -> None:
    if os.name == "nt":
        return
    try:
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass


# Our Cursor hook commands (current `scripts/cursor_hook.py`, older `.cursor/hooks/*`), as a
# whole path token; a user's `~/bin/cursor_hook.py` or `/x/scripts/cursor_hook.py` is not ours.
_CURSOR_OUR_HOOK_RE = re.compile(
    r"""(?:^|[\s"'])(?:\./)?(?:scripts[/\\]cursor_hook\.py|\.cursor[/\\]hooks[/\\]"""
    r"""(?:gate-check\.sh|protect-gate\.sh|gate_check\.py|protect_gate\.py|session_start\.py))"""
    r"""(?=$|[\s"';|&])"""
)


def cursor_hook_entries(python_cmd: str) -> "dict[str, list[dict]]":
    """Our Cursor hook entries (sessionStart handoff + phase-gate checks)."""

    def hook_cmd(name: str) -> str:
        return f"{python_cmd} -I scripts/cursor_hook.py {name}"  # -I: no PYTHONPATH/user site

    return {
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
    }


def is_our_cursor_hook(entry: object) -> bool:
    return isinstance(entry, dict) and bool(
        _CURSOR_OUR_HOOK_RE.search(str(entry.get("command") or ""))
    )


def merge_cursor_hooks(data: dict, python_cmd: str) -> dict:
    """Replace only our entries; keep other keys, events, and user hooks (in order)."""
    merged = {"version": 1, **data}
    hooks = dict(merged.get("hooks") or {})
    for event, ours in cursor_hook_entries(python_cmd).items():
        current = hooks.get(event)
        kept = [e for e in current if not is_our_cursor_hook(e)] if isinstance(current, list) else []
        hooks[event] = kept + ours
    merged["hooks"] = hooks
    return merged


def _update_hooks_json(python_cmd: str, path: Path = HOOKS_JSON) -> "str | None":
    """Merge our hooks into .cursor/hooks.json (if present). Returns why it was skipped, or None."""
    escaped = _escape(path)
    if escaped:
        print(f"Warning: {escaped}; left unchanged (never written through a link).")
        return escaped
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"Warning: {path} unreadable ({exc}); left unchanged. Fix it and rerun install-hooks.")
        return f"{path.name} unreadable"
    if not isinstance(data, dict) or not isinstance(data.get("hooks", {}), dict):
        print(f"Warning: {path} has an unexpected shape; left unchanged.")
        return f"{path.name} has an unexpected shape"
    text = json.dumps(merge_cursor_hooks(data, python_cmd), ensure_ascii=False, indent=2) + "\n"
    if path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
    return None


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


# Claude Code runs hook commands in sh (Git Bash on Windows): pick python3, else python, at
# run time, so the committed settings.json works on every machine (no install-time path).
CLAUDE_PYTHON = '"$(command -v python3 || command -v python || echo python3)"'


def claude_hook_entries(python_cmd: str = CLAUDE_PYTHON) -> "dict[str, list[dict]]":
    """Our Claude Code hook entries (SessionStart handoff + PreToolUse phase gate)."""
    handoff_cmd = (
        f'{python_cmd} -I "$CLAUDE_PROJECT_DIR/scripts/handoff_session_context.py" --format claude-json'
    )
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


def merge_claude_settings(data: dict, python_cmd: str = CLAUDE_PYTHON) -> dict:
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


_HOST_PYTHON = '"$(command -v python3 || command -v python || echo python3)"'
# Hook commands may run in a subfolder (Codex: the session cwd): start at the git root.
_GIT_ROOT = "$(git rev-parse --show-toplevel)"
_HOOK_ROOT_RE = r"""(?:\$\(git rev-parse --show-toplevel\)[/\\]|\./)?"""
_CODEX_OUR_HOOK_RE = re.compile(
    r"""(?:^|[\s"'])""" + _HOOK_ROOT_RE + r"""scripts[/\\](?:codex_hook|handoff_session_context)\.py(?=$|[\s"';|&])"""
)
_ANTIGRAVITY_OUR_HOOK_RE = re.compile(
    r"""(?:^|[\s"'])""" + _HOOK_ROOT_RE + r"""scripts[/\\](?:antigravity_hook|handoff_session_context)\.py(?=$|[\s"';|&])"""
)


def is_our_codex_hook(hook: object) -> bool:
    return isinstance(hook, dict) and bool(
        _CODEX_OUR_HOOK_RE.search(str(hook.get("command") or ""))
    )


def is_our_antigravity_hook(hook: object) -> bool:
    if not isinstance(hook, dict):
        return False
    cmd = str(hook.get("command") or "")
    # The Windows form holds an absolute path (maybe of a moved folder): known by its text.
    return bool(_ANTIGRAVITY_OUR_HOOK_RE.search(cmd)) or any(
        mark in cmd for mark in ("--format antigravity-json", _ANTIGRAVITY_DENY_REASON)
    )


def _codex_hook_entries() -> dict:
    py = _HOST_PYTHON
    return {
        "SessionStart": [
            {
                "matcher": "startup|resume|clear|compact|fork",
                "hooks": [
                    {
                        "type": "command",
                        "command": f'{py} -I "{_GIT_ROOT}/scripts/handoff_session_context.py" --format codex-json',
                        "timeout": 10,
                    }
                ],
            }
        ],
        "PreToolUse": [
            {
                "matcher": "Bash|apply_patch|Edit|Write",
                "hooks": [
                    {
                        "type": "command",
                        "command": f'{py} -I "{_GIT_ROOT}/scripts/codex_hook.py" || exit 2',
                        "timeout": 10,
                    }
                ],
            }
        ],
    }


def merge_codex_hooks(data: dict) -> dict:
    merged = dict(data)
    hooks = dict(merged.get("hooks") or {})
    for event, ours in _codex_hook_entries().items():
        current = hooks.get(event)
        kept = []
        if isinstance(current, list):
            for entry in current:
                inner = entry.get("hooks") if isinstance(entry, dict) else None
                if not isinstance(inner, list):
                    kept.append(entry)
                    continue
                remain = [h for h in inner if not is_our_codex_hook(h)]
                if remain:
                    kept.append({**entry, "hooks": remain})
        hooks[event] = kept + ours
    merged["hooks"] = hooks
    if "description" not in merged:
        merged["description"] = "Phase-gate PreToolUse and SessionStart handoff."
    return merged


_ANTIGRAVITY_DENY_REASON = "phase-gate hook could not run; run install-hooks"


def _antigravity_commands(windows: bool, root: Path, python_cmd: str) -> "tuple[str, str]":
    """(SessionStart, PreToolUse) commands. Antigravity lets the call through when a hook
    fails, so a gate that cannot start answers deny itself. It runs them in sh, or in
    cmd.exe on Windows (no `$(...)`: use the path known at install time)."""
    deny = f'{{"decision":"deny","reason":"{_ANTIGRAVITY_DENY_REASON}"}}'
    if windows:
        base = f'{python_cmd} -I "{root}\\scripts\\'
        return (
            f'{base}handoff_session_context.py" --format antigravity-json',
            f'{base}antigravity_hook.py" || echo {deny}',
        )
    base = f'{_HOST_PYTHON} -I "{_GIT_ROOT}/scripts/'
    return (
        f'{base}handoff_session_context.py" --format antigravity-json',
        f"{base}antigravity_hook.py\" || echo '{deny}'",
    )


def _antigravity_hook_block() -> dict:
    windows = os.name == "nt"
    session_cmd, gate_cmd = _antigravity_commands(
        windows, ROOT, python_command_string() if windows else ""
    )
    return {
        "enabled": True,
        "SessionStart": [
            {
                "type": "command",
                "command": session_cmd,
                "timeout": 10,
            }
        ],
        "PreToolUse": [
            {
                "matcher": "write_file|edit_file|run_command|write_to_file|replace_file_content",
                "hooks": [
                    {
                        "type": "command",
                        "command": gate_cmd,
                        "timeout": 10,
                    }
                ],
            }
        ],
    }


def merge_antigravity_hooks(data: dict) -> dict:
    merged = dict(data)
    merged["phase-gate"] = _antigravity_hook_block()
    return merged


def _update_json_hooks(path: Path, merge, root: Path = ROOT) -> "str | None":
    escaped = _escape(path, root)
    if escaped:
        print(f"Warning: {escaped}; left unchanged (never written through a link).")
        return escaped
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"Warning: {path} unreadable ({exc}); left unchanged. Fix it and rerun install-hooks.")
            return f"{path.name} unreadable"
        if not isinstance(data, dict):
            print(f"Warning: {path} has an unexpected shape; left unchanged.")
            return f"{path.name} has an unexpected shape"
    text = json.dumps(merge(data), ensure_ascii=False, indent=2) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
    return None


def _update_claude_settings(root: Path = ROOT) -> "str | None":
    """Merge our hooks into .claude/settings.json. Returns why it was skipped, or None."""
    path = root / ".claude" / "settings.json"
    escaped = _escape(path, root)
    if escaped:
        print(f"Warning: {escaped}; left unchanged (never written through a link).")
        return escaped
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
    merged = merge_claude_settings(data)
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


def _git_out(*args: str) -> "str | None":
    proc = subprocess.run(["git", *args], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


def _same_path(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return a.resolve() == b.resolve()


# Lives in the git folder, so switching to a branch without the gate files (or with other
# versions of them) cannot take it away. It reads the gate state itself, then runs the
# repo's own check when that is there. Keep the state rule equal to phase_gate.can_commit.
GIT_HOOK = f"""#!/bin/sh
{GIT_HOOK_MARK}: written by scripts/install_hooks.py, do not edit
name=$(basename "$0")
root=$(git rev-parse --show-toplevel) || exit 1
state="$(git rev-parse --git-common-dir)/phase-gate.json" || exit 1
is() {{ grep -Eq "^ *\\"$1\\" *: *$2 *,?[[:space:]]*$" "$state"; }}
if [ -e "$state" ] && ! is enabled false; then
  if ! {{ is enabled true && is allow_commit true && is verify_approved true; }}; then
    echo "phase-gate: commit blocked (the gate is on)." >&2
    if [ -f "$root/scripts/gate.sh" ]; then
      echo "  After Review and the human check: ./scripts/gate.sh approve-verify, then allow-commit." >&2
      echo "  Small work: ./scripts/gate.sh off" >&2
    else
      echo "  This branch has no gate files: switch back to the branch you were working on." >&2
    fi
    exit 1
  fi
fi
if [ -f "$root/.githooks/$name" ] && [ -f "$root/scripts/_phase_gate_check.py" ]; then
  bash "$root/.githooks/$name" "$@" || exit 1
fi
if [ -x "$0.user" ]; then exec "$0.user" "$@"; fi
exit 0
"""


FORWARD_HOOK = f"""#!/bin/sh
{GIT_HOOK_MARK}: written by scripts/install_hooks.py, do not edit
hook="$(git rev-parse --show-toplevel 2>/dev/null)/.githooks/$(basename "$0")"
if [ -x "$hook" ]; then exec "$hook" "$@"; fi
exit 0
"""


def _git_common() -> "Path | None":
    out = _git_out("rev-parse", "--git-common-dir")
    return (ROOT / out).resolve() if out else None


def _install_git_hooks() -> "str | None":
    """Write our pre-commit / pre-merge-commit into the git folder; a reason on failure.
    The user's own hook of that name is kept as `<name>.user` and runs after ours."""
    common = _git_common()
    if common is None:
        return "git folder not found"
    hooks = common / "hooks"
    if os.path.islink(hooks) or (hooks.exists() and not hooks.is_dir()):
        return f"{hooks} is not a plain folder"
    hooks.mkdir(exist_ok=True)
    names = ("pre-commit", "pre-merge-commit")
    theirs = []
    for name in names:
        path = hooks / name
        if not os.path.lexists(path):
            continue
        if path.is_file() and GIT_HOOK_MARK in path.read_text(encoding="utf-8", errors="replace"):
            continue
        if os.path.lexists(hooks / f"{name}.user"):
            return f"{path} is not ours and {name}.user exists already: merge the two by hand"
        theirs.append(name)
    # Other hooks the team keeps in .githooks/ (commit-msg, pre-push, ...) go on running.
    texts = dict.fromkeys(names, GIT_HOOK)
    for path in sorted((ROOT / ".githooks").glob("*")):
        name = path.name
        if name in names or "." in name or not (path.is_file() and os.access(path, os.X_OK)):
            continue
        target = hooks / name
        if os.path.lexists(target) and not (
            target.is_file() and GIT_HOOK_MARK in target.read_text(encoding="utf-8", errors="replace")
        ):
            print(f"Warning: .githooks/{name} does not run: {target} exists. Merge the two by hand.")
            continue
        texts[name] = FORWARD_HOOK
    # Written in full before anything is moved, and put back when a step fails.
    ready: "list[tuple[str, Path]]" = []
    moved: "list[str]" = []
    try:
        for name, text in texts.items():
            fd, tmp = tempfile.mkstemp(dir=str(hooks), prefix=f".{name}.")
            ready.append((tmp, hooks / name))
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.chmod(tmp, 0o755)
        for name in theirs:
            os.rename(hooks / name, hooks / f"{name}.user")
            moved.append(name)
        for tmp, target in ready:
            os.replace(tmp, target)
    except OSError as exc:
        for name in moved:
            os.replace(hooks / f"{name}.user", hooks / name)
        for tmp, _ in ready:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return str(exc)
    for name in theirs:
        print(f"Kept your {name} hook as {name}.user (runs after the phase gate).")
    # Older installs pointed git at the tracked .githooks/ folder. Unset: git then uses
    # <git folder>/hooks in every worktree, also after the project folder is moved.
    subprocess.run(["git", "config", "--local", "--unset-all", "core.hooksPath"], check=False)
    if _git_out("config", "--get", "core.hooksPath"):  # set outside this repo (global)
        subprocess.run(["git", "config", "--local", "core.hooksPath", str(hooks)], check=True)
    return commit_hook_problem(ROOT)


def preflight(root: Path = ROOT, force: bool = False) -> "str | None":
    """Why install must stop before touching git config, or None to go ahead."""
    top = _git_out("rev-parse", "--show-toplevel")
    if top is None:
        return f"{root} is not a git repository. Run `git init` first."
    if not _same_path(Path(top), root):
        return (
            f"This template is inside another git repository ({top}), not at its root.\n"
            "Monorepo / subfolder install is not supported: copy the template to a repo root "
            "(or `git init` this folder as its own repo)."
        )
    if force:
        return None
    reasons = []
    current = _git_out("config", "--get", "core.hooksPath")
    common = _git_common()
    ours = [root / ".githooks", *([common / "hooks"] if common else [])]
    if current and not any(_same_path(root / current, o) for o in ours):
        reasons.append(f"core.hooksPath is already set to {current!r}")
    if (root / ".husky").is_dir():
        reasons.append(".husky/ exists (husky manages git hooks)")
    if (root / ".pre-commit-config.yaml").is_file():
        reasons.append(".pre-commit-config.yaml exists (pre-commit framework)")
    if not reasons:
        return None
    return (
        "Another git hook manager is in use:\n  - " + "\n  - ".join(reasons) + "\n"
        "Installing the phase gate in .git/hooks would stop those hooks from running.\n"
        "Rerun with --force to override (then call their hooks from .git/hooks/pre-commit.user yourself)."
    )


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Install phase-gate git hooks and agent hooks.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Install the git hooks even if another hooksPath / husky / pre-commit is in use.",
    )
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    stop = preflight(ROOT, force=args.force)
    if stop:
        print(f"install-hooks stopped: {stop}", file=sys.stderr)
        return 1
    python_cmd = python_command_string()

    failed = _install_git_hooks()
    if failed:
        print(f"install-hooks stopped: git hooks NOT installed ({failed}).", file=sys.stderr)
        return 1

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
        ROOT / "scripts" / "codex_hook.py",
        ROOT / "scripts" / "antigravity_hook.py",
        ROOT / "scripts" / "install_hooks.py",
        ROOT / "scripts" / "new_project.py",
        ROOT / ".cursor" / "hooks" / "gate-check.sh",
        ROOT / ".cursor" / "hooks" / "protect-gate.sh",
        ROOT / ".cursor" / "hooks" / "gate_check.py",
        ROOT / ".cursor" / "hooks" / "protect_gate.py",
        ROOT / ".cursor" / "hooks" / "session_start.py",
        ROOT / "scripts" / "handoff_session_context.py",
    ]
    chmod_failed = False
    for path in executables:
        escaped = _escape(path)
        if escaped:
            print(f"FAILED to chmod +x ({escaped}): left as is; hooks NOT gated (symlink).")
            chmod_failed = True
        elif path.is_file():
            _chmod_exec(path)

    _sync_gate_state()
    cursor_skipped = _update_hooks_json(python_cmd)
    claude_skipped = _update_claude_settings()
    codex_skipped = _update_json_hooks(ROOT / ".codex" / "hooks.json", merge_codex_hooks)
    antigravity_skipped = _update_json_hooks(ROOT / ".agents" / "hooks.json", merge_antigravity_hooks)
    _warn_disabled_hooks(ROOT)
    _apply_vscode_explorer_settings()

    print("Installed: .git/hooks/pre-commit, pre-merge-commit (stay when you switch branches)")
    print(f"Python for hooks: {python_cmd}")
    if cursor_skipped:
        print(
            f"FAILED to install Cursor hooks ({cursor_skipped}): Cursor tool calls are NOT gated."
        )
    if claude_skipped:
        print("Chat handoff: Cursor sessionStart only")
        print(
            f"Phase gate hooks: Cursor preToolUse only. FAILED to install Claude Code hooks "
            f"({claude_skipped}): Claude Code tool calls are NOT gated."
        )
    else:
        print("Chat handoff: Cursor sessionStart + Claude Code SessionStart (.claude/settings.json)")
        print("Phase gate hooks: Cursor preToolUse + Claude Code PreToolUse (start a new Claude Code session)")
    if codex_skipped:
        print(f"FAILED to install Codex hooks ({codex_skipped}): Codex tool calls are NOT gated.")
    else:
        print("Phase gate hooks: Codex PreToolUse (.codex/hooks.json; trust hooks with /hooks)")
    if antigravity_skipped:
        print(
            f"FAILED to install Antigravity hooks ({antigravity_skipped}): "
            "Antigravity tool calls are NOT gated."
        )
    else:
        print("Phase gate hooks: Antigravity PreToolUse (.agents/hooks.json)")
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
    if cursor_skipped or chmod_failed or codex_skipped or antigravity_skipped:
        return 1
    return 1 if claude_skipped and claude_skipped != ".claude/ not found" else 0


if __name__ == "__main__":
    raise SystemExit(main())
