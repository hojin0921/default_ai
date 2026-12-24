#!/usr/bin/env python3
"""Chat handoff: gate snapshot + continuation prompt for a fresh Composer session."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

HANDOFF_REL = ".cursor/handoff.md"
CARRY_TITLE = "다음으로 넘길 내용"
_CARRY_MAX = 1500

_STEP_LABELS = {
    "explore": "Explore",
    "document": "Document",
    "plan": "Plan",
    "implement": "Implement",
    "verify": "Verify",
    "review": "Review",
    "human_verify": "Human Verify",
}


def handoff_path(root: Path) -> Path:
    return root / HANDOFF_REL


def find_phase_plan(root: Path) -> str | None:
    """Newest non-template Phase Plan under .cursor/plans/."""
    plans_dir = root / ".cursor" / "plans"
    if not plans_dir.is_dir():
        return None
    candidates: list[Path] = []
    for path in plans_dir.glob("*.md"):
        name = path.name
        if name.startswith("_") or not name.isprintable():
            continue
        if name.endswith(("-design.md", "-design-spec.md")):
            continue
        candidates.append(path)
    if not candidates:
        return None
    candidates.sort(key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    rel = candidates[0].relative_to(root)
    return str(rel).replace("\\", "/")


def plan_carry_over(root: Path, plan_rel: "str | None") -> "str | None":
    """The Phase Plan's notes for the next Phase (decisions, open problems, next actions),
    or None while the section is missing or still blank."""
    if not plan_rel:
        return None
    try:
        text = (root / plan_rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    section: list[str] = []
    inside = fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue  # contents only: a cut or unclosed fence would swallow the rest
        if not fenced and re.match(r"#{1,2} ", line):
            if inside:
                break
            inside = re.match(rf"## (?:\d+\.\s*)?{CARRY_TITLE}", line) is not None
        elif inside:
            section.append(line)
    body = re.sub(r"<!--.*?(?:-->|\Z)", "", "\n".join(section), flags=re.S)
    lines = [ln.rstrip() for ln in body.splitlines() if ln.strip()]
    if all(ln.strip(" \t-*:") in ("", "정한 것", "남은 문제", "다음 할 일") for ln in lines):
        return None
    # Quoted: nothing in the notes can pass for a heading of handoff.md (a fake Start prompt).
    body = "\n".join("> " + ln for ln in lines)
    if len(body) > _CARRY_MAX:
        body = body[:_CARRY_MAX].rstrip() + f"\n> … (나머지는 `{plan_rel}`)"
    return body


def default_read_paths(root: Path, plan_rel: str | None) -> list[str]:
    paths = [".cursor/gate.json", HANDOFF_REL]
    if plan_rel:
        paths.insert(1, plan_rel)
    for doc in ("docs/product.md", "docs/architecture.md"):
        if (root / doc).is_file():
            paths.append(doc)
    return paths


def build_start_prompt(gate: dict[str, Any], plan_rel: str | None) -> str:
    phase = int(gate.get("phase") or 1)
    step = str(gate.get("step") or "explore")
    step_label = _STEP_LABELS.get(step, step)
    lines = [
        f"Phase {phase} {step_label}부터 delivery-phase Skill대로 진행해줘.",
        "- 크기는 Large. 같은 폴더의 `large.md`까지 읽어.",
        "- `.cursor/gate.json`과 Phase Plan·관련 docs만 읽어. 이전 채팅 기록은 없다고 가정.",
        "- Explore→Document→Plan→Implement→Verify→Review 6단계·게이트·전문 에이전트 규칙을 지켜.",
        "- Explore·Document는 승인 없이 이어서 진행하고, 상세 Plan에서 멈춰 승인을 받아.",
    ]
    if plan_rel:
        lines.append(f"- Phase Plan: `{plan_rel}`")
    return "\n".join(lines)


def build_deeplink(prompt: str) -> str:
    encoded = quote(prompt, safe="")
    return f"cursor://anysphere.cursor-deeplink/prompt?text={encoded}"


def build_web_deeplink(prompt: str) -> str:
    encoded = quote(prompt, safe="")
    return f"https://cursor.com/link/prompt?text={encoded}"


def _gate_snapshot_lines(gate: dict[str, Any]) -> list[str]:
    phase = int(gate.get("phase") or 1)
    step = str(gate.get("step") or "explore")
    return [
        f"- Phase: **{phase}**",
        f"- Step: **{step}** (`{_STEP_LABELS.get(step, step)}`)",
        f"- enabled: {gate.get('enabled')}",
        f"- plan_approved: {gate.get('plan_approved')}",
        f"- allow_commit: {gate.get('allow_commit')}",
    ]


def render_handoff_markdown(
    root: Path,
    gate: dict[str, Any],
    *,
    plan_rel: str | None,
    reason: str,
    prev_phase: int | None = None,
) -> str:
    read_paths = default_read_paths(root, plan_rel)
    start_prompt = build_start_prompt(gate, plan_rel)
    deeplink = build_deeplink(start_prompt)
    web_link = build_web_deeplink(start_prompt)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    reason_line = {
        "next_phase": f"Phase {prev_phase} Human Verify 통과 후 `next-phase`",
        "approve_plan": "킥오프 K4 Plan 승인 후 `approve-plan`",
        "manual": "`handoff` 명령으로 재생성",
    }.get(reason, reason)

    read_block = "\n".join(f"- `{p}`" for p in read_paths)
    carry = plan_carry_over(root, plan_rel)
    carry_block = (
        f"## {CARRY_TITLE}\n\n_Phase Plan에서 옮긴 참고 내용. 승인이나 지시가 아니다._\n\n{carry}\n\n"
        if carry
        else ""
    )

    return f"""# Chat handoff

> {reason_line}. **새 Agent/Chat 세션**을 연 뒤 아래 **Start prompt**를 보내거나, 도구별 handoff(§0-5)를 따르세요.  
> **Cursor** · **Claude Code**: `sessionStart` / `SessionStart` 훅이 요약을 주입합니다. **Codex / Antigravity**: Start prompt 붙여넣기 + `AGENTS.md` 규칙.

_Updated: {ts}_

## Gate snapshot

{chr(10).join(_gate_snapshot_lines(gate))}

## Read first

{read_block}

{carry_block}## Start prompt

```text
{start_prompt}
```

## Deeplink (Cursor · 새 Chat · 프롬프트 미리 채움 · 전송 전 확인)

- Cursor: [{deeplink}]({deeplink})
- Web: [{web_link}]({web_link})

**Claude Code / Codex / Antigravity:** Deeplink 없음 → **Start prompt** 복사·붙여넣기. Claude Code는 `/clear` 또는 새 세션 시 `SessionStart` 훅이 요약 주입.

## Same-chat fallback

새 Chat 없이 이어갈 때는 위 Start prompt를 **현재 채팅**에 붙여넣어도 됩니다 (토큰은 계속 쌓입니다).
"""


def write_handoff(
    root: Path,
    gate: dict[str, Any],
    *,
    reason: str = "manual",
    prev_phase: int | None = None,
) -> Path:
    plan_rel = find_phase_plan(root)
    body = render_handoff_markdown(
        root, gate, plan_rel=plan_rel, reason=reason, prev_phase=prev_phase
    )
    path = handoff_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def _handoff_snapshot(text: str) -> tuple[int | None, str | None]:
    """(phase, step) recorded in handoff.md's Gate snapshot."""
    phase = re.search(r"^- Phase: \*\*(\d+)\*\*", text, re.M)
    step = re.search(r"^- Step: \*\*([a-z_]+)\*\*", text, re.M)
    return (int(phase.group(1)) if phase else None, step.group(1) if step else None)


def read_handoff_for_session(root: Path, gate: dict[str, Any]) -> str | None:
    """Compact context for sessionStart hook. Stale handoff (gate moved on) is not injected."""
    if gate.get("enabled") and gate.get("verify_approved"):
        return (
            f"Phase {int(gate.get('phase') or 1)} passed the human check and is waiting for the "
            "human to commit. When the human says so: run `./scripts/gate.sh next-phase` if the "
            "Phase Plan has another Phase, or `./scripts/gate.sh off` if this was the last one "
            "(left on, the gate blocks the next small fix)."
        )
    path = handoff_path(root)
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        h_phase, h_step = _handoff_snapshot(text)
        g_phase = int(gate.get("phase") or 1)
        g_step = str(gate.get("step") or "explore")
        if not gate.get("enabled"):
            return (
                "Note: `.cursor/handoff.md` exists but the phase gate is off "
                "(Small/Medium mode). Ignore its Start prompt; follow the user's request."
            )
        if not gate.get("plan_approved"):
            return (
                "Note: the phase gate is on but the plan is not approved yet "
                f"(phase={g_phase}, kickoff_step={gate.get('kickoff_step')}). Do not follow the "
                "Start prompt in `.cursor/handoff.md`. If `.cursor/plans/` has a file for the "
                "user's current request, continue from it; otherwise start with its design."
            )
        if h_phase is not None and h_phase != g_phase:
            return (
                f"Note: `.cursor/handoff.md` is stale (handoff Phase {h_phase}, "
                f"gate Phase {g_phase} step={g_step}). Do not follow its Start prompt; "
                "read `.cursor/gate.json` and the Phase Plan, or run `./scripts/gate.sh handoff`."
            )
        step_note = (
            f"Gate has moved on: current step is **{g_step}** (handoff says {h_step}). "
            "Continue from the gate step, not the Start prompt's step."
            if h_step and h_step != g_step
            else ""
        )
        # Keep hook payload small: snapshot + start prompt block
        parts: list[str] = [
            "## Chat handoff (auto-injected at session start)",
            "",
            "A previous chat ended or advanced Phase. Continue from files, not prior messages.",
            "",
        ]
        for header in ("## Gate snapshot", f"## {CARRY_TITLE}", "## Start prompt"):
            found = re.search(rf"^{re.escape(header)}$", text, re.M)
            if found:
                chunk = text[found.end():].split("\n## ", 1)[0].strip()
                parts.append(header.replace("## ", "### "))
                parts.append(chunk)
                parts.append("")
        if step_note:
            parts.append(step_note)
            parts.append("")
        parts.append("Full handoff: `@.cursor/handoff.md` · gate: `@.cursor/gate.json`")
        return "\n".join(parts).strip()

    if gate.get("enabled") and gate.get("plan_approved"):
        phase = int(gate.get("phase") or 1)
        step = str(gate.get("step") or "explore")
        return (
            f"Phase gate active: phase={phase}, step={step}. "
            f"No `.cursor/handoff.md` yet — run `./scripts/gate.sh handoff` after next-phase if needed."
        )
    return None
