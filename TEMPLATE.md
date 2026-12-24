# AI Project Template v1

복사해서 쓰는 **AI 개발 프로토콜** 템플릿.
`AGENTS.md` · Skills · (Cursor면) Hooks를 레포에 묶어,
사람·AI가 같은 Phase 워크플로로 일하게 한다.

```
Human(목표·채팅 승인·사용자 테스트)
  → AI(Skills: kickoff / delivery-phase + senior-* 역할; 선택 후 gate.sh 대행)
    → Hooks(gate) + Plans + Docs + Tests
```

## 6축 + 확장

| 축 | 위치 | 목적 |
|----|------|------|
| Rules | `AGENTS.md`, `.cursor/rules/` | AI 행동 |
| Skills | `.cursor/skills/` · `.claude/skills/` · `.agents/skills/` (내용 동일) | 킥오프·Phase·gate + **시니어 역할** |
| Hooks | `.cursor/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, `.agents/hooks.json` | 구현/커밋 차단 · 게이트 파일 직접 수정 차단 |
| Docs | `docs/` | 프로젝트 지식 |
| Plans | `.cursor/plans/` | 전체 Plan + Phase 상세 |
| Tests | AI Verify + User Test Guide + 실행 가이드 | 검증·실행 |
| Human Review | 사람 + `docs/ai/agent-workflow.md` | 승인·검수 |

Skills는 워크플로(`project-kickoff` / `delivery-phase` / `phase-gate`)와 역할(`senior-architect` / `pm` / `design` / `dev` / `qa` / `security`)로 나뉜다.  
한 채팅의 오케스트레이터가 단계마다 전문 에이전트(`senior-*`)를 띄움. **담당 산출물 건너뛰기 금지** — Verify(코드 Phase)는 **`senior-security` Phase diff**, 마지막 Review는 **`senior-security` branch 전체**. 사람 승인은 K2 설계(Stack 포함)·K4 전체 계획+Phase 1 상세·Phase 2부터 상세 Plan·Review 뒤 사람 확인 1회에만 있고 나머지 단계는 자동으로 이어진다. 사람용: [`guide.md`](guide.md) §2-2 · §3-5.

Plugins에 해당하는 것: **이 레포 전체를 템플릿으로 복사**하면 Skills+Hooks+Rules가 함께 간다.
(나중에 Cursor Marketplace Plugin으로 재패키징 가능.)

핵심 흐름 (Large / 킥오프):

```
K1 질문 → K2 전체 설계 합의 → K3 docs → K4 Phase Plan + Phase 1 상세 (+ UI면 senior-design)
  → Human Review (채팅 선택 1회 → Phase 1 Implement부터)
  → Phase 2…N: Explore → Document → Plan (+ UI면 senior-design) → (채팅 승인 + approve-design-spec if UI)
             → Implement (senior-dev) → Verify (senior-qa ∥ senior-security, 민감 변경은 2회) → Review
             → (마지막 Phase Review: senior-security branch 전체) → Human Verify
  → 다음 Phase …
```

기존 앱의 Large는 킥오프 없이 영향 조사 → 설계+계획 승인 1회 → 위 Phase 흐름으로 간다.

**기본은 Small/Medium.** Small은 Implement→Verify만(에이전트 없음). Medium은 Explore 후 짧은 Plan, 보안 1회. 기준: `delivery-phase` § Task size.
Phase 0 = bootstrap (제품 없이 docs만). 제품 설명이면 킥오프 K1부터. Delivery Phase는 1부터, Large는 6단계 필수.

## 디렉터리

```
├── AGENTS.md / CLAUDE.md
├── TEMPLATE.md
├── README.md
├── .env.example / .gitignore / .cursorignore
├── .gitignore.project   # new-project가 새 프로젝트의 .gitignore로 사용 (AI 규칙·스킬은 커밋)
├── .gitignore.project-local  # --local-only일 때 덧붙임 (AI 파일도 git 제외)
├── .vscode/settings.json, settings.json.project   # .project → 새 프로젝트의 settings.json
├── .project-skeleton/   # new-project가 쓰는 빈 README·docs 골격
├── .cursor/
│   ├── rules/
│   ├── skills/          # Cursor. 동일 내용: .claude/skills/ , .agents/skills/
│   ├── agents/          # 전문 에이전트. Claude: .claude/agents/ , Antigravity: .agents/agents/ , Codex: .codex/agents/
│   ├── hooks.json + hooks/   # gate-check, protect-gate, session_start.py (Cursor)
│   ├── gate.json        # 로컬 상태 (git 추적 안 함, .gitignore)
│   └── plans/_template.md, _design-template.md
├── .claude/settings.json  # Claude Code PreToolUse(게이트) + SessionStart(handoff)
├── .claude/skills/      # Claude Code
├── .claude/agents/
├── .agents/skills/      # Codex · Antigravity
├── .agents/agents/      # Antigravity
├── .codex/agents/       # Codex TOML
├── .githooks/pre-commit, pre-merge-commit
├── scripts/gate.sh, gate.cmd, gate.ps1, _gate_cli.py,
│   install-hooks.sh, install-hooks.cmd, install-hooks.ps1, install_hooks.py,
│   new-project.sh, new-project.cmd, new-project.ps1, new_project.py (템플릿에만),
│   phase-gate-check.sh, _phase_gate_check.py, cursor_hook.py, claude_hook.py,
│   handoff_session_context.py, _verify_phase_gate.py (게이트 자체 검증, 템플릿에만)
├── scripts/lib/         # phase_gate.py, gate_hook.py, chat_handoff.py, python_exec.py, safe_path.py
├── docs/ ... + docs/ai/agent-workflow.md
└── src/.gitkeep
```

## 클론 후 한 번

**macOS / Linux / Git Bash**

```bash
./scripts/install-hooks.sh
./scripts/gate.sh status   # 기본 enabled:false (Small 마찰 없음)
```

**Windows (CMD / PowerShell)**

```bat
scripts\install-hooks.cmd
scripts\gate.cmd status
```

공통: `python scripts/_gate_cli.py status`

Large: 채팅에서 Plan 승인 (터미널: `on` → (K2 합의 후) `approve-design` → `kickoff phase_plan` → `approve-plan`. `on`과 `approve-plan`을 한 번에 묶지 않음)

## Phase 0 조건

- bootstrap / docs 작성 요청 시
- Docs 비어 있음 **그리고** 초기·문서화 작업일 때

일반 Small은 Docs TODO로 막지 않는다.

## 사람 가이드

- 사용법 요약: 원본 템플릿 [`guide.md`](guide.md) (권장: `new-project` 스크립트 — `.cursor/gate.json`·템플릿 전용 파일(`.github/`, 자체 검증·new-project 스크립트) 제외 복사, README·docs는 `.project-skeleton/` 빈 양식 (guide.md는 복사), `.gitignore.project` → `.gitignore` 로 AI 규칙·스킬은 커밋하고 게이트 상태·개인 설정은 제외(`--local-only`면 AI 파일 전체 제외), `.vscode/settings.json.project` → `.vscode/settings.json` 로 탐색기에서 AI 파일 숨김)
- 프롬프트·게이트 상세: `docs/ai/agent-workflow.md`
