#!/usr/bin/env python3
"""CLI for scripts/gate.sh — human advances the phase gate."""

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

import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

from lib.chat_handoff import (  # noqa: E402
    build_deeplink,
    build_start_prompt,
    find_phase_plan,
    write_handoff,
)
from lib.phase_gate import (  # noqa: E402
    _GIT_ENV_DROP,
    VALID_KICKOFF_STEPS,
    VALID_STEPS,
    can_advance_to,
    commit_hook_problem,
    find_repo_root,
    gate_source_warning,
    load_gate,
    mirror_path,
    reset_phase_delivery_flags,
    save_gate,
)


def _warn_commit_hook(root) -> None:
    problem = commit_hook_problem(root)
    if problem:
        print(
            f"phase-gate: git commits are NOT locked ({problem}). "
            "Run install-hooks once on this computer (scripts/install-hooks.sh or .cmd).",
            file=sys.stderr,
        )


def _emit_handoff_note(root, gate, *, reason: str, prev_phase: "int | None" = None) -> None:
    path = write_handoff(root, gate, reason=reason, prev_phase=prev_phase)
    plan_rel = find_phase_plan(root)
    prompt = build_start_prompt(gate, plan_rel)
    link = build_deeplink(prompt)
    rel = path.relative_to(root)
    print(
        f"handoff: wrote {rel}\ndeeplink: {link}",
        file=sys.stderr,
    )


def _uncommitted(root) -> "list[str] | None":
    """Changed or new files git reports; [] outside a repo, None when git cannot tell."""
    if mirror_path(root) is None:
        return []
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotePath=false", "-c", "core.fsmonitor=false",
             "--no-optional-locks", "-C", str(root),
             "status", "--porcelain", "--untracked-files=normal"],
            capture_output=True, encoding="utf-8", errors="replace", timeout=30,
            env={k: v for k, v in os.environ.items() if k not in _GIT_ENV_DROP},
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return res.stdout.splitlines() if res.returncode == 0 else None


_ADVANCE_CHECK_STEPS = frozenset(
    {"document", "plan", "implement", "verify", "review", "human_verify"}
)
# Going back from Verify or later to a step where code can change again: the earlier
# verification no longer covers the code, so verify_approved / allow_commit are cleared.
# Any current step that is not itself a code-change step (verify+, or a missing / unknown
# value) counts as "back"; so does any move to a code-change step while verify_approved
# is set. Review / Human Verify -> Verify also clears them (Verify starts over, and code
# writes are open again until Review). Moving forward never clears them.
_CODE_CHANGE_STEPS = frozenset({"explore", "document", "plan", "implement"})
_AFTER_VERIFY_STEPS = frozenset({"review", "human_verify"})


def main(argv: "list[str]") -> int:
    root = find_repo_root(ROOT)
    if not argv:
        print("missing command", file=sys.stderr)
        return 1
    cmd = argv[0]

    if cmd == "status":
        gate = load_gate(root)
        warning = gate_source_warning(gate, root)
        if warning:
            print(warning, file=sys.stderr)
        if gate.get("enabled"):
            _warn_commit_hook(root)
        print(json.dumps(gate, ensure_ascii=False, indent=2))
        return 0

    gate = load_gate(root)

    if cmd == "on":
        # A new Large starts at Phase 1; `on <phase>` resumes a project that was switched off.
        raw_phase = argv[1] if len(argv) > 1 else "1"
        if not (raw_phase.isascii() and raw_phase.isdigit() and len(raw_phase) <= 4 and int(raw_phase)):
            print("usage: gate.sh on [phase number, default 1]", file=sys.stderr)
            return 1
        gate["enabled"] = True
        gate["plan_approved"] = False
        gate["design_approved"] = False
        reset_phase_delivery_flags(gate)
        gate["kickoff_step"] = "discover"
        gate["phase"] = int(raw_phase)
        gate["step"] = "explore"
        save_gate(gate, root)
        _warn_commit_hook(root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "off":
        gate["enabled"] = False
        gate["allow_commit"] = False
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "approve-design":
        if not gate.get("enabled"):
            gate["enabled"] = True
            reset_phase_delivery_flags(gate)  # approvals left over from before `off`
        gate["design_approved"] = True
        gate["kickoff_step"] = "docs"
        gate["plan_approved"] = False
        gate["allow_commit"] = False
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "kickoff":
        if len(argv) < 2:
            print(
                f"usage: gate.sh kickoff <{'|'.join(VALID_KICKOFF_STEPS)}>",
                file=sys.stderr,
            )
            return 1
        kstep = argv[1]
        if kstep not in VALID_KICKOFF_STEPS:
            print(f"invalid kickoff_step: {kstep}", file=sys.stderr)
            return 1
        gate["kickoff_step"] = kstep
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "approve-plan":
        if not gate.get("design_approved"):
            print(
                "approve-plan requires design_approved=true "
                "(run ./scripts/gate.sh approve-design first)",
                file=sys.stderr,
            )
            return 1
        if not gate.get("enabled"):
            gate["enabled"] = True
        gate["plan_approved"] = True
        gate["kickoff_step"] = "done"
        gate["step"] = "explore"
        reset_phase_delivery_flags(gate)
        save_gate(gate, root)
        gate = load_gate(root)
        _emit_handoff_note(root, gate, reason="approve_plan")
        print(json.dumps(gate, ensure_ascii=False, indent=2))
        return 0

    if cmd == "approve-explore":
        gate["explore_approved"] = True
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "approve-document":
        gate["document_approved"] = True
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd in ("approve-plan-body", "approve-design-spec") and gate.get("enabled"):
        if gate.get("step") != "plan":
            print(
                f"{cmd} requires step=plan (now step={gate.get('step')}). "
                "Finish the Phase Plan first, then let the human approve it.",
                file=sys.stderr,
            )
            return 1

    if cmd == "approve-plan-body":
        gate["plan_body_approved"] = True
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "phase-ui":
        if len(argv) < 2 or argv[1] not in ("true", "false"):
            print("usage: gate.sh phase-ui true|false", file=sys.stderr)
            return 1
        has_ui = argv[1] == "true"
        if gate.get("enabled") and has_ui != bool(gate.get("phase_has_ui")):
            if gate.get("step") != "plan":
                print(
                    f"phase-ui requires step=plan to change (now step={gate.get('step')}). "
                    "Run advance plan, then let the human approve the Plan again.",
                    file=sys.stderr,
                )
                return 1
            gate["plan_body_approved"] = False  # approved for the other UI scope
        gate["phase_has_ui"] = has_ui
        if not gate["phase_has_ui"]:
            gate["design_spec_approved"] = False
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "approve-design-spec":
        if not gate.get("phase_has_ui"):
            print(
                "approve-design-spec requires phase_has_ui=true "
                "(run ./scripts/gate.sh phase-ui true during Plan when UI is in scope)",
                file=sys.stderr,
            )
            return 1
        gate["design_spec_approved"] = True
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "approve-verify":
        if gate.get("enabled") and gate.get("step") not in _AFTER_VERIFY_STEPS:
            print(
                f"approve-verify requires step=review (now step={gate.get('step')}). "
                "Finish Verify and Review (advance review) first; the human checks once, "
                "after Review.",
                file=sys.stderr,
            )
            return 1
        gate["verify_approved"] = True
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "advance":
        if len(argv) < 2:
            print(f"usage: gate.sh advance <{'|'.join(VALID_STEPS)}>", file=sys.stderr)
            return 1
        step = argv[1]
        if step not in VALID_STEPS:
            print(f"invalid step: {step}", file=sys.stderr)
            return 1
        if step in _ADVANCE_CHECK_STEPS:
            ok, msg = can_advance_to(gate, step)
            if not ok:
                print(msg, file=sys.stderr)
                return 1
        reset = (
            step in _CODE_CHANGE_STEPS
            and (gate.get("step") not in _CODE_CHANGE_STEPS or bool(gate.get("verify_approved")))
        ) or (step == "verify" and gate.get("step") in _AFTER_VERIFY_STEPS)
        if reset and (gate.get("verify_approved") or gate.get("allow_commit")):
            print(
                f"advance {step}: back from {gate.get('step')} -> verify_approved and "
                "allow_commit cleared; run approve-verify and allow-commit again after "
                "the next Verify and Review.",
                file=sys.stderr,
            )
        if reset:
            gate["verify_approved"] = False
            gate["allow_commit"] = False
        # Going (back) to Explore/Document/Plan may change the plan: approve it again.
        if step in ("explore", "document", "plan"):
            if gate.get("plan_body_approved") or gate.get("design_spec_approved"):
                print(f"advance {step}: Plan approval cleared; approve the Plan again.",
                      file=sys.stderr)
            gate["plan_body_approved"] = False
            gate["design_spec_approved"] = False
        if step == "explore":
            gate["explore_approved"] = False
        if step in ("explore", "document"):
            gate["document_approved"] = False
        # No human approval for these two: moving on records that the step is done.
        if gate.get("step") == "explore" and step == "document":
            gate["explore_approved"] = True
        if gate.get("step") == "document" and step == "plan":
            gate["document_approved"] = True
        gate["step"] = step
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "allow-commit":
        if gate.get("enabled") and not gate.get("verify_approved"):
            print(
                "allow-commit requires verify_approved=true "
                "(run ./scripts/gate.sh approve-verify after Review and the human check)",
                file=sys.stderr,
            )
            return 1
        gate["allow_commit"] = True
        save_gate(gate, root)
        if gate.get("enabled"):
            print(
                "commit unlocked: the human commits now. Then, when the human says so: "
                "`next-phase` if the Plan has another Phase, or `off` if this was the last one.",
                file=sys.stderr,
            )
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "deny-commit":
        gate["allow_commit"] = False
        save_gate(gate, root)
        print(json.dumps(load_gate(root), ensure_ascii=False, indent=2))
        return 0

    if cmd == "next-phase":
        if argv[1:] not in ([], ["--allow-dirty"]):
            print("usage: gate.sh next-phase [--allow-dirty]", file=sys.stderr)
            return 1
        if gate.get("enabled") and (
            gate.get("step") not in ("review", "human_verify") or not gate.get("verify_approved")
        ):
            print(
                "next-phase requires step=review|human_verify and verify_approved=true "
                f"(now step={gate.get('step')} verify_approved={gate.get('verify_approved')}). "
                "Finish Verify and Review, then approve-verify after the human check.",
                file=sys.stderr,
            )
            return 1
        if gate.get("enabled") and "--allow-dirty" not in argv[1:]:
            dirty = _uncommitted(root)
            if dirty is None:
                print(
                    "next-phase stopped: git status failed, so uncommitted changes cannot be "
                    "checked. Fix git, or if the human chooses to go on: next-phase --allow-dirty",
                    file=sys.stderr,
                )
                return 1
            if dirty:
                shown = "\n".join(f"  {line}" for line in dirty[:10])
                more = f"\n  ... and {len(dirty) - 10} more" if len(dirty) > 10 else ""
                print(
                    f"next-phase stopped: {len(dirty)} uncommitted change(s). next-phase locks "
                    f"commits again, so the human should commit first:\n{shown}{more}\n"
                    "If the human chooses to go on without committing: next-phase --allow-dirty",
                    file=sys.stderr,
                )
                return 1
        prev_phase = int(gate.get("phase") or 1)
        gate["phase"] = prev_phase + 1
        gate["step"] = "explore"
        # Clears verify_approved and allow_commit: commit before next-phase.
        reset_phase_delivery_flags(gate)
        save_gate(gate, root)
        gate = load_gate(root)
        _emit_handoff_note(root, gate, reason="next_phase", prev_phase=prev_phase)
        print(json.dumps(gate, ensure_ascii=False, indent=2))
        return 0

    if cmd == "handoff":
        _emit_handoff_note(root, gate, reason="manual")
        print(json.dumps(gate, ensure_ascii=False, indent=2))
        return 0

    if cmd == "handoff-url":
        plan_rel = find_phase_plan(root)
        print(build_deeplink(build_start_prompt(gate, plan_rel)))
        return 0

    print(f"unknown command: {cmd}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
