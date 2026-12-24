#!/usr/bin/env bash
# Phase gate controls. Prefer human chat choice → Agent runs this; terminal is equivalent.
# Do not edit .cursor/gate.json directly.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${ROOT}/scripts/_gate_cli.py"

usage() {
  cat <<'EOF'
Usage: ./scripts/gate.sh <command> [args]

  status                 Show current gate
  on [phase]             Enable Large from Phase 1 (or the given Phase); clears approvals
  off                    Disable gate (Small work)
  approve-design         design_approved=true, kickoff_step=docs
  kickoff <step>         Set kickoff_step (discover|design|docs|phase_plan|done)
  approve-plan           requires design_approved; plan_approved=true, kickoff_step=done, step=explore
  approve-explore        Optional: mark Explore done (advance document does it; no human approval needed)
  approve-document       Optional: mark Document done (advance plan does it; no human approval needed)
  approve-plan-body      senior-pm Plan body approved (this Phase)
  phase-ui true|false    Mark current Delivery Phase UI scope (Plan step)
  approve-design-spec    senior-design visual spec approved (requires phase_has_ui)
  approve-verify         Human check passed (this Phase; step review, after Verify + Review)
  advance <step>         Set step (explore|document|plan|implement|verify|review|human_verify)
  allow-commit           Allow git commit (requires verify_approved when enabled)
  deny-commit            Disallow git commit
  next-phase             phase+=1, step=explore (resets Phase flags; writes .cursor/handoff.md)
                         Stops on uncommitted changes; --allow-dirty goes on anyway
  handoff                Regenerate .cursor/handoff.md from current gate (no advance)
  handoff-url            Print cursor deeplink for new Chat (stdout)

Enforcement source of truth: .git/phase-gate.json (.cursor/gate.json is a view)
EOF
}

if [[ $# -lt 1 ]]; then
  usage
  exit 1
fi

# python3, else python (Windows Git Bash often has only `python`); neither -> fail closed.
if command -v python3 >/dev/null 2>&1; then PYTHON=python3
elif command -v python >/dev/null 2>&1; then PYTHON=python
else
  echo "gate.sh: python3/python not found on PATH" >&2
  exit 1
fi
# -I: ignore PYTHONPATH/user site and keep scripts/ off sys.path.
exec "$PYTHON" -I "$PY" "$@"
