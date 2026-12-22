#!/usr/bin/env python3
"""Host-neutral PreToolUse decision shared by the Cursor and Claude Code gate hooks.

`decide_pre_tool` returns a deny reason (str) or None (allow). Output formats live in the
adapters (`.cursor/hooks/gate_check.py`, `scripts/claude_hook.py`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .phase_gate import (
    can_commit,
    can_write_code,
    code_write_block_hint,
    extract_tool_path,
    gate_cli_hint,
    is_code_path,
    is_gate_file,
    is_gate_infra_path,
    load_gate,
    shell_disables_gate,
    shell_is_git_commit,
    shell_mutates_gate,
    shell_runs_encoded_script,
    shell_writes_code,
    shell_writes_gate_file,
)


# Tools that never write. Anything else (incl. unknown tools) gets the full check.
_READ_ONLY_TOOLS = frozenset(
    {"Read", "Glob", "Grep", "LS", "NotebookRead", "WebFetch", "WebSearch", "TodoWrite"}
)


def _tool_input(payload: dict[str, Any]) -> dict[str, Any]:
    tool_input = payload.get("tool_input") or {}
    if isinstance(tool_input, str):
        try:
            tool_input = json.loads(tool_input)
        except json.JSONDecodeError:
            tool_input = {}
    return tool_input if isinstance(tool_input, dict) else {}


def _shell_reason(
    command: str, gate: dict[str, Any], root: Path, cwd: str | None = None
) -> str | None:
    if shell_runs_encoded_script(command):
        return (
            "phase-gate: PowerShell -EncodedCommand is always blocked (gate on or off): "
            "the hook cannot inspect its content. Pass the script with -Command or -File."
        )
    if shell_mutates_gate(command) or shell_writes_gate_file(command, root, cwd):
        return (
            "phase-gate: do not edit .cursor/gate.json or its mirror (.git/phase-gate.json) "
            f"via shell. After an explicit human chat choice, run {gate_cli_hint()} … "
            "(or ask the human to run the same command)."
        )
    if gate.get("enabled") and shell_disables_gate(command, root, cwd):
        return (
            "phase-gate: blocked while the gate is enabled: this shell command touches "
            "gate tooling (.githooks, .git/hooks, .git/config or git config writes, "
            ".cursor/hooks, .claude/settings*.json, ~/.claude/settings.json, anything under "
            "scripts/) or discards state (git stash, reset --hard, clean -x, "
            f"checkout/restore .). A human may run {gate_cli_hint()} off first."
        )
    # can_commit first: the alias lookup in shell_is_git_commit runs git only when needed.
    if not can_commit(gate) and shell_is_git_commit(command, root):
        hint = ""
        if gate.get("enabled") and gate.get("allow_commit") and not gate.get("verify_approved"):
            hint = " verify_approved=false; run approve-verify before allow-commit."
        elif gate.get("enabled") and not gate.get("allow_commit"):
            hint = " allow_commit=false; pick 통과 in chat (approve-verify + allow-commit)."
        return (
            "phase-gate: git commit blocked (also merge, pull, cherry-pick, revert, rebase, "
            "am, commit-tree, update-ref and git aliases that create commits)."
            + hint + f" Or {gate_cli_hint()} off for Small work."
        )
    code_path = shell_writes_code(command, root, cwd)
    if code_path and not can_write_code(gate):
        hint = code_write_block_hint(gate)
        return (
            f"phase-gate: shell write to code path blocked ({code_path}). "
            f"step={gate.get('step')}." + (f" Hint: {hint}" if hint else "")
        )
    return None


def _path_reason(path: str, gate: dict[str, Any], root: Path) -> str | None:
    if is_gate_file(path, root):
        return (
            "phase-gate: Agent cannot modify .cursor/gate.json or its mirror "
            "(.git/phase-gate.json) directly. "
            f"After an explicit human chat choice, run {gate_cli_hint()} … "
            "(or human runs the same command)."
        )
    if gate.get("enabled") and is_gate_infra_path(path, root):
        return (
            f"phase-gate: gate tooling is read-only while the gate is enabled ({path}). "
            f"A human may run {gate_cli_hint()} off first."
        )
    if is_code_path(path, root) and not can_write_code(gate):
        hint = code_write_block_hint(gate)
        return (
            "phase-gate: code write blocked.\n"
            f"  enabled={gate.get('enabled')} plan_approved={gate.get('plan_approved')} "
            f"phase={gate.get('phase')} step={gate.get('step')}\n"
            f"  explore_approved={gate.get('explore_approved')} "
            f"document_approved={gate.get('document_approved')} "
            f"plan_body_approved={gate.get('plan_body_approved')} "
            f"phase_has_ui={gate.get('phase_has_ui')} "
            f"design_spec_approved={gate.get('design_spec_approved')} "
            f"verify_approved={gate.get('verify_approved')}\n"
            + (f"  Hint: {hint}\n" if hint else "")
            + "  Each Delivery step needs its specialist + approve-* before advance."
        )
    return None


def decide_pre_tool(payload: dict[str, Any], root: Path) -> str | None:
    """Deny reason for one tool call (Cursor or Claude Code payload), or None to allow.

    Any tool whose input carries a `command` string (Bash, PowerShell, Monitor, Shell) is
    checked as shell; Cursor's beforeShellExecution stops after the shell checks.
    Relative paths are judged in the payload `cwd` (Claude Code and Cursor both send it;
    the Bash tool keeps `cd` between calls) as well as at the repo root.
    """
    gate = load_gate(root)
    raw_cwd = payload.get("cwd")
    cwd = raw_cwd if isinstance(raw_cwd, str) and os.path.isabs(raw_cwd) else None
    tool = str(payload.get("tool_name") or payload.get("tool") or "")
    hook_event = str(payload.get("hook_event_name") or "")
    if tool in _READ_ONLY_TOOLS:
        return None
    tool_input = _tool_input(payload)

    raw_command = tool_input.get("command")
    command = raw_command if isinstance(raw_command, str) else ""
    if not command:
        command = str(payload.get("command") or "")
    is_shell = hook_event == "beforeShellExecution" or (
        bool(command) and (tool in ("Shell", "Bash") or isinstance(raw_command, str))
    )

    if is_shell:
        reason = _shell_reason(command, gate, root, cwd)
        if reason or hook_event == "beforeShellExecution":
            return reason

    path = extract_tool_path(tool_input)
    if not path:
        return None
    reason = _path_reason(path, gate, root)
    if reason or not cwd or os.path.isabs(os.path.expanduser(path)):
        return reason
    # A relative path is judged at the repo root and in the payload cwd: deny if either does.
    return _path_reason(os.path.join(cwd, path), gate, root)
