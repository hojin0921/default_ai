---
name: phase-gate
description: >-
  Explains the phase gate (.git/phase-gate.json mirror, view .cursor/gate.json, scripts/gate.sh). Prefer
  AskQuestion (or host equivalent) when available; else Korean numbered text.
  Agent passes human approval points only after an explicit choice; other
  steps advance automatically. Use when the
  user mentions gate, approve-plan, approve-design, kickoff, allow-commit,
  phase enforcement, or commit blocked by phase-gate.
---

# Phase Gate

## Model

Source of truth: `.git/phase-gate.json` (mirror). `.cursor/gate.json` is an untracked view of the same state. Outside a git repo, `gate.json` alone is used.

| Field | Meaning |
|-------|---------|
| `enabled` | Large enforcement on/off (Small → off) |
| `plan_approved` | Whole Phase Plan approved |
| `design_approved` | Kickoff overall design agreed |
| `explore_approved` | Explore done (this Phase). Set by `advance document`; no human approval |
| `document_approved` | Document done (this Phase). Set by `advance plan`; no human approval |
| `plan_body_approved` | **senior-pm** Plan body approved (this Phase) |
| `phase_has_ui` | Current Delivery Phase includes UI (`phase-ui true`) |
| `design_spec_approved` | **senior-design** visual spec approved (UI Phase) |
| `verify_approved` | Human check passed (this Phase). Set by `approve-verify` at step `review` |
| `phase` | Current Delivery Phase number |
| `step` | explore\|document\|plan\|implement\|verify\|review\|human_verify |
| `kickoff_step` | discover\|design\|docs\|phase_plan\|done |
| `allow_commit` | git commit allowed |

## Gate CLI (OS)

Run the same commands on every OS; only the wrapper differs.

| OS | Wrapper | Example |
|----|---------|---------|
| macOS / Linux / Git Bash | `./scripts/gate.sh` | `./scripts/gate.sh status` |
| Windows CMD / PowerShell | `.\scripts\gate.cmd` | `.\scripts\gate.cmd status` |
| Any (Agent on Windows) | `python scripts/_gate_cli.py` | `python scripts/_gate_cli.py approve-plan` |

**Orchestrator on Windows:** use `python scripts/_gate_cli.py <subcommand>` in Shell (PowerShell does not run `./scripts/gate.sh`). Humans may use `gate.cmd` instead.

## Channel (default: chat)

Human approval points are listed in `delivery-phase` (`large.md`) § 사람 승인 지점: K2 design, K4 (whole
plan + Phase 1 detail together), the detail Plan of each later Phase, and one human check per Phase
after Review (기존 앱 Large: design and plans are one approval). At these points **do not** advance the gate
or implement until the human picks an option in **this** turn.

Everything else advances **without asking**. The orchestrator runs these itself once the step
is really done: `kickoff phase_plan` (after K3), `advance document`, `advance plan`,
`phase-ui true|false`, `advance verify`, `advance review` (after the required security rounds
passed), `handoff`. Never run an `approve-*`, `advance implement` (first time in a Phase),
`allow-commit`, `next-phase` or `off` without the human's choice. After 통과 with nothing to
commit, `next-phase` is covered by that choice. Going back with `advance implement` to fix a Verify/Review finding inside the approved Plan needs no choice.

`on` when the size is Large and the gate is off (new product: end of K1; 기존 앱 Large: right after
announcing the size): run it without asking (it only locks). It starts at Phase 1; `on 3` resumes a
project that was switched off during Phase 3 (all approvals are asked again). If a gate is already enabled with work in progress, ask first: `on` resets it.
Going back with `advance explore|document|plan` clears the Plan approvals; ask for them again.
`approve-plan-body` / `approve-design-spec` work only at step `plan`.

### How to present the choice

1. **Prefer `AskQuestion`** (or the host equivalent, e.g. Claude Code
   `AskUserQuestion`) when available — one single-select question, Korean
   option labels (same wording as below). This may render as a clickable card.
2. **If unavailable**, fall back to a short Korean numbered `1` / `2` / `3`
   list in chat. Do not invent a fake button UI in markdown.
3. After an unambiguous choice, run the matching gate CLI command(s) for that option (one decision per turn; a menu item may bundle a documented set). Use `./scripts/gate.sh` on macOS/Linux, `.\scripts\gate.cmd` on Windows, or `python scripts/_gate_cli.py` everywhere (required for Agent on Windows). Then run `status` and report briefly.
4. If the choice is unclear, ask again — do not run mutating `gate.sh`.
5. For K2/K4 and Phase detail Plan: the **same reply** must contain a fenced ```mermaid block and a `글 흐름: … → …` line **above** AskQuestion.  
   Never AskQuestion about a picture that is not in this message.  
   They also include **지금 볼 곳**. Files: open the path in the editor (Cursor: `Cmd+P` / `Ctrl+P`).  
   Prompt wording: 바로 위 한눈 그림(이 답변에 그린 Mermaid와 글 흐름). Name the path when there is a file.
- Phase 사람 확인 메뉴는 Review까지 끝난 뒤에만 낸다. 필요한 보안 점검이 모두 `통과`하기 전이나 Verify 단계에서는 금지. 메뉴 앞에 **직접 확인 가이드**.

Humans may run the same CLI themselves (equivalent).

Spawned specialists (`senior-*` agents) **must not** run mutating `gate.sh`. Only the orchestrator: approvals after an explicit human choice this turn, automatic steps when the step is done.

### Menu options (Korean — AskQuestion labels or text numbers)

**After K1 이해 요약:** no menu. Show the summary + 한눈 그림 and continue to K2.

**After K2 overall design Draft**

1. 추천 조합(<이름>)으로 설계를 합의하고, 문서 정리와 전체·1단계 계획까지 진행해 주세요  
   → `./scripts/gate.sh approve-design` → K3 docs → `./scripts/gate.sh kickoff phase_plan` → K4 Draft, then stop  
2. 대안 조합(<이름>)으로 설계를 합의하고, 문서 정리와 전체·1단계 계획까지 진행해 주세요  
   → 설계 파일의 Stack을 대안으로 바꾼 뒤 1과 같다  
3. 설계 내용을 수정해 주세요 (문서화는 아직 하지 않음)  
4. 지금은 보류할게요  

사람이 언어를 이미 말했으면 대안이 없으므로 2를 뺀다. 다른 조합을 직접 적으면 설계를 그 조합에 맞게 고치고 메뉴를 다시 낸다.

**After K3 docs:** no menu. List the docs written, run `./scripts/gate.sh kickoff phase_plan`, continue to K4.

**After whole plan + Phase 1 detail (K4)**

1. 전체 계획과 1단계 상세 계획을 승인하고, 1단계를 만들어 주세요  
   → `approve-plan` → `advance document` → `advance plan` → `phase-ui true|false` → `approve-plan-body` → (UI면) `approve-design-spec` → `advance implement` → **`senior-dev`**. Stop at the first command that fails.  
   Do **not** run `on` with `approve-plan` (`on` clears `design_approved`).  
2. 계획 내용을 수정해 주세요 (지금은 승인하지 않음)  
   — same/next message may include edit details  
3. 지금은 보류할게요. 나중에 이어갈게요  

**After Delivery Explore / Document (Phase 2부터):** no menu.
Explore needs the **senior-pm** verdict `설계 충분` (`보완 필요` → ask the one 보완 질문 first). Then
`./scripts/gate.sh advance document` → Document → `./scripts/gate.sh advance plan` → Plan.

**After Phase detail Plan (step plan, Phase 2부터)**

Chat must include **senior-pm** Plan + (if UI) **senior-design** spec + 한눈 그림 + **지금 볼 곳**.  
AskQuestion: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 <Plan 경로> 를 연 뒤 어떻게 할까요?`

1. 이 상세 계획을 승인하고, 이제 구현해 주세요  
   → `./scripts/gate.sh approve-plan-body`  
   → UI Phase: `./scripts/gate.sh approve-design-spec` (after `phase-ui true` + design spec in reply)  
   → `./scripts/gate.sh advance implement`  
   → **`senior-dev`** only (Stack is already decided at K2 or in this Plan)  
2. 상세 계획을 수정해 주세요 (구현은 아직 하지 않음)  
3. 지금은 보류할게요  

**기존 앱 Large — 설계+계획 한 파일 후** (`delivery-phase` § 기존 앱 Large)

1. 이 설계와 계획대로 진행해 주세요  
   → `approve-design` → `approve-plan` → `advance document` → docs 반영 → `advance plan` → `phase-ui true|false` → `approve-plan-body` → (UI) `approve-design-spec` → `advance implement` → **`senior-dev`**. Stop at the first command that fails.  
2. 수정해 주세요 (구현은 아직 하지 않음)  
3. 지금은 보류할게요  

**After Implement:** no menu. When the work and related tests are done:
→ `./scripts/gate.sh advance verify` then launch **senior-qa** ∥ (code Phase) **senior-security** 1차 (parallel)

**After Verify:** no menu. When QA is done and the required security rounds passed:
→ `./scripts/gate.sh advance review` → **senior-qa** → **senior-architect** → (last Phase) branch-wide **senior-security**  
Small/Medium with the gate on: run `advance review` without the Review agents, then show the menu below.

**After Review — 사람 확인 (Human Verify · Phase에서 한 번)**

Chat must include, in this order: Verify·Review 결과 요약(고친 것, 남긴 지적) → 보안 점검 결과 → (**last** Phase) **실행 가이드** (준비 / 실행 / 접속) → **역할 기여** (역할 / 만든 것 / 어떻게 쓰이는지) → **직접 확인 가이드** (실행 / 확인 / 기대 / 실패 시) → menu.
AskQuestion prompt (N = `gate.json` `phase`): `Phase N을 직접 플레이해 보신 결과는 어떤가요?`
Protocol/docs-only: `Phase N을 직접 확인해 보신 결과는 어떤가요?`

Do **not** put 커밋 / `git commit` / `allow-commit` in option labels. Humans commit themselves.

1. 직접 확인해 보니 통과예요. 이 Phase를 마무리해 주세요
   → `./scripts/gate.sh approve-verify` then `./scripts/gate.sh allow-commit` (unlocks hook only; do not `git commit`), then **stop**: `커밋한 뒤 “다음”이라고 하시면 Phase N+1 상세 계획까지 진행합니다.`
   → 마지막 Phase이면 `next-phase`를 실행하지 않는다: `커밋한 뒤 “끝”이라고 하시면 게이트를 끄고 마칩니다.` → “끝”이면 `./scripts/gate.sh off` (켜 두면 다음 작은 수정이 막힌다)
   → 커밋할 변경이 없으면 멈추지 않고 바로 다음으로 간다
2. 아직 문제 있어요. 같은 Phase에서 고쳐 주세요
   → `./scripts/gate.sh advance implement` → fix → Verify → Review → this menu again
   — same/next message may include what’s wrong / how to fix
3. 지금은 보류할게요

With the gate enabled, `advance review` works only from Verify, and `approve-verify` only at step `review` (or `human_verify`).
During Review and after `approve-verify`, code writes are blocked. To change code: `./scripts/gate.sh advance implement` (clears `verify_approved` / `allow_commit`) → fix → Verify → Review.
While commit is not allowed, commit-creating git commands (`merge` / `pull` / `cherry-pick` / `revert` / `rebase` / `am` …) are blocked as well (hook + `.githooks/pre-merge-commit`); non-committing forms (`--ff-only`, `--no-commit`, `--abort`) stay allowed.

**사람이 “다음”이라고 하면**

→ `./scripts/gate.sh next-phase`, then Explore → Document → Plan, then stop (no code).
`next-phase`는 커밋 잠금을 다시 건다. 커밋하지 않은 변경이 있으면 멈추고 목록을 출력한다 → 목록을 보여 주고 `1. 커밋하고 올게요 / 2. 커밋하지 않고 다음 Phase로 가 주세요`를 묻는다. 2번일 때만 `next-phase --allow-dirty`.

**Chat handoff (토큰 절약 · 권장):** `next-phase` / `approve-plan` writes `.cursor/handoff.md`. Continue in this chat and mention the file in one line. Only when the human wants a new Chat, stop, read that file and show **## 새 Chat handoff**:
- Gate snapshot (phase/step) + **다음으로 넘길 내용** (Phase Plan의 같은 절에서 옮긴 것)
- **Start prompt** (copy-paste fenced block) — **모든 도구**
- Host-specific line (pick one):
  - **Cursor:** Deeplink from handoff (click → new Chat, confirm send). `sessionStart` hook injects summary.
  - **Claude Code:** New session or `/clear` → `SessionStart` hook (`.claude/settings.json`) injects summary; or paste Start prompt.
  - **Codex / Antigravity:** New Agent chat → `SessionStart` hook (`.codex/hooks.json`, `.agents/hooks.json`) injects summary; if it did not run (Codex: trust it in `/hooks`), paste Start prompt.
- 새 Chat은 토큰 절약용 **권장**일 뿐 멈춤 지점이 아니다. 선택이 없으면 이 채팅에서 계속한다.

**approve-plan (K4 → Phase 1):** also writes `.cursor/handoff.md`. Same rule: continue in this chat, one-line notice; show the **## 새 Chat handoff** block only when the human wants a new Chat.

When the human picks the **edit** option with extra instructions in the same
or next message, apply those edits and then re-offer the choice UI. Do not
treat “edit” alone as approval.

## Equivalent CLI

**macOS / Linux / Git Bash**

```bash
./scripts/install-hooks.sh          # once per clone
./scripts/gate.sh status
./scripts/gate.sh on                # Large reset from Phase 1 (`on 3`: from Phase 3)
./scripts/gate.sh approve-design
./scripts/gate.sh kickoff phase_plan
./scripts/gate.sh approve-plan
./scripts/gate.sh approve-plan-body
./scripts/gate.sh phase-ui true|false
./scripts/gate.sh approve-design-spec
./scripts/gate.sh advance document|plan|implement|verify|review
./scripts/gate.sh approve-verify
./scripts/gate.sh allow-commit
./scripts/gate.sh next-phase            # stops on uncommitted changes (--allow-dirty)
./scripts/gate.sh handoff              # regenerate .cursor/handoff.md only
./scripts/gate.sh handoff-url            # print deeplink (stdout)
./scripts/gate.sh off
```

**Windows (CMD / PowerShell)** — same subcommands, different wrapper:

```bat
scripts\install-hooks.cmd
scripts\gate.cmd status
scripts\gate.cmd on
REM … (replace gate.sh with gate.cmd)
```

**Cross-platform (Agent on Windows, or any OS)**

```bash
python scripts/_gate_cli.py status
python scripts/_gate_cli.py approve-plan
# … same subcommands as gate.sh
```

## Agent rules

- Never edit `.cursor/gate.json` or `.git/phase-gate.json` directly (Write/StrReplace/Delete or shell redirect).
- Human approval points: `gate.sh` only after explicit human choice this turn (AskQuestion
  answer, numbered reply, or human already ran the CLI).
- Automatic steps: finish the step's artifact first, then advance. Do not ask for approval there.
- Do not pass an approval point on vague “proceed / approve somehow” without a clear selection.
- Never offer a chat option whose label is about unlocking or making a git commit.
- If blocked by hooks, re-offer AskQuestion (or text menu) or show the equivalent
  `./scripts/gate.sh` line.
