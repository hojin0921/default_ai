#!/usr/bin/env python3
"""Host-neutral PreToolUse decision shared by Cursor, Claude Code, Codex, and Antigravity.

`decide_pre_tool` returns a deny reason (str) or None (allow). Output formats live in the
adapters (`scripts/cursor_hook.py`, `scripts/claude_hook.py`, `scripts/codex_hook.py`,
`scripts/antigravity_hook.py`).
"""

from __future__ import annotations

import json
import os
import re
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
    substitution_next_to_write,
    shell_is_git_commit,
    shell_mutates_gate,
    shell_runs_encoded_script,
    shell_writes_code,
    shell_writes_gate_file,
)


# Tools that never write. Anything else (incl. unknown tools) gets the full check.
_READ_ONLY_TOOLS = frozenset(
    {
        "Read",
        "Glob",
        "Grep",
        "LS",
        "NotebookRead",
        "WebFetch",
        "WebSearch",
        "TodoWrite",
        "read_file",
        "search_web",
        "list_resources",
        "read_resource",
        "ask_question",
    }
)

_APPLY_PATCH_PATH = re.compile(
    r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.M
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
        if substitution_next_to_write(command):
            return (
                "phase-gate: blocked while the gate is enabled: `$(...)`, backticks or `<(...)` "
                "in the same command as a write (>, cp, rm, tee, ...), so the hook cannot tell "
                "what is written. Not a permission problem: run the substitution first in its "
                "own command, then use the literal value. Plain `T=$(mktemp -d)`, `$(date)`, "
                "`$(cat f)`, `$(lsof ...)`, `$(curl -s ...)` are allowed."
            )
        return (
            "phase-gate: blocked while the gate is enabled: this shell command touches "
            "gate tooling (.githooks, .git/hooks, .git/config or git config writes, "
            ".cursor/hooks, .claude/settings*.json, ~/.claude/settings.json, anything under "
            "scripts/) or discards state (git stash, reset --hard, clean -x, "
            f"checkout/restore .). A human may run {gate_cli_hint()} off first."
            + _variable_path_hint(command)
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
            f"step={gate.get('step')}." + (f" Hint: {hint}" if hint else "") + _scratch_hint(command)
        )
    return None


def _variable_path_hint(command: str) -> str:
    if "/tmp/" not in command or not re.search(r"=[\"']?(?:/private)?/tmp/", command):
        return ""
    return (
        " Only meant to touch a temp folder? The hook cannot tell what the variable holds: "
        "write the /tmp/... path out in full instead of $VAR and run it again."
    )


def _scratch_hint(command: str) -> str:
    """How to write a premise check in a temp folder so that it is not taken for repo code."""
    if "/tmp/" not in command:
        return ""
    return (
        " Temp-folder check: run `mkdir -p /tmp/<dir>` as its own command first, then start with "
        "`cd /tmp/<dir> && ...`; literal path, code in a file (cat > x.py <<'EOF'), no repo path, "
        "no `..`, cp, mv, curl or export."
    )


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
            + "  Each Delivery step needs its specialist; the Plan and the check after Review also need human approval."
        )
    return None


def _normalize_host_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Map Antigravity `toolCall` payloads onto the Cursor/Claude field names."""
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return payload
    args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}
    name = str(tool_call.get("name") or "")
    mapped = dict(payload)
    tool_input = dict(args)
    if isinstance(args.get("Path"), str) and "path" not in tool_input:
        tool_input["path"] = args["Path"]
    if isinstance(args.get("CommandLine"), str):
        tool_input["command"] = args["CommandLine"]
        mapped["tool_name"] = "Bash" if name == "run_command" else name
    else:
        mapped["tool_name"] = name
    mapped["tool_input"] = tool_input
    return mapped


def apply_patch_paths(command: str) -> list[str]:
    """File paths named in a Codex `apply_patch` body."""
    return [m.group(1).strip() for m in _APPLY_PATCH_PATH.finditer(command) if m.group(1).strip()]


def decide_pre_tool(payload: dict[str, Any], root: Path) -> str | None:
    """Deny reason for one tool call, or None to allow.

    Accepts Cursor / Claude Code payloads, Codex (`Bash`, `apply_patch`), and Antigravity
    (`toolCall.name` / `toolCall.args`). Any tool whose input carries a `command` string
    (Bash, PowerShell, Monitor, Shell) is checked as shell, except Codex `apply_patch`
    whose `command` is a patch body. Relative paths are judged in the payload `cwd` as
    well as at the repo root.
    """
    payload = _normalize_host_payload(payload)
    gate = load_gate(root)
    raw_cwd = payload.get("cwd")
    cwd = raw_cwd if isinstance(raw_cwd, str) and os.path.isabs(raw_cwd) else None
    tool = str(payload.get("tool_name") or payload.get("tool") or "")
    hook_event = str(payload.get("hook_event_name") or payload.get("hookEventName") or "")
    if tool in _READ_ONLY_TOOLS:
        return None
    tool_input = _tool_input(payload)

    raw_command = tool_input.get("command")
    command = raw_command if isinstance(raw_command, str) else ""
    if tool in ("apply_patch", "Edit", "Write") and (
        tool == "apply_patch" or command.lstrip().startswith("*** Begin Patch")
    ):
        paths = apply_patch_paths(command)
        if not paths:
            if gate.get("enabled"):
                return (
                    "phase-gate: apply_patch with no parseable file paths blocked "
                    "while the gate is enabled."
                )
            return None
        for path in paths:
            reason = _path_reason(path, gate, root)
            if reason:
                return reason
            if cwd and not os.path.isabs(os.path.expanduser(path)):
                reason = _path_reason(os.path.join(cwd, path), gate, root)
                if reason:
                    return reason
        return None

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
