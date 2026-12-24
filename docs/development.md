# Development

<!-- 새 프로젝트: package.json / README / CI를 확인한 뒤 채운다. -->

## Prerequisites

- **Python 3.8+** (gate CLI, Cursor hooks, git pre-commit)
- **Git**
- **Cursor:** Phase Gate 쓰기 차단 + sessionStart handoff. **Claude Code:** PreToolUse + SessionStart. **Codex:** `.codex/hooks.json` (첫 사용 시 `/hooks`로 신뢰). **Antigravity:** `.agents/hooks.json`. git pre-commit은 공통.

## AI template setup (once per clone)

| OS | Install hooks | Gate status |
|----|---------------|-------------|
| macOS / Linux / Git Bash | `./scripts/install-hooks.sh` | `./scripts/gate.sh status` |
| Windows CMD | `scripts\install-hooks.cmd` | `scripts\gate.cmd status` |
| Windows PowerShell | `.\scripts\install-hooks.ps1` | `.\scripts\gate.cmd status` |
| Any (Python) | `python scripts/install_hooks.py` | `python scripts/_gate_cli.py status` |

- Skills: `.cursor/skills/` (동일 내용: `.claude/skills/`, `.agents/skills/`)
- Hooks: `.cursor/hooks.json` (Cursor gate + sessionStart), `.claude/settings.json` (Claude Code PreToolUse gate + SessionStart handoff) — `install-hooks`가 Python 경로 설정
- Large 시: 채팅에서 승인 선택. 킥오프는 `approve-design` → `kickoff phase_plan` → `approve-plan` (`on`과 `approve-plan`을 한 번에 묶지 않음). 이후 `advance`(Explore→Document→Plan, Implement→Verify→Review는 승인 없이 Agent가 진행). Review 뒤 사람 확인을 통과하면 커밋 잠금 해제는 채팅 1번(통과) 또는 gate CLI `allow-commit`. `git commit`은 사람이 직접.
- **Windows Agent:** PowerShell/CMD에서는 `./scripts/gate.sh` 대신 `python scripts/_gate_cli.py <명령>` 사용.
- **Python 선택:** `.sh` 래퍼는 `python3` → 없으면 `python`. Windows `.cmd`/`.ps1` 래퍼는 `py -3` 우선 → 없으면 `python`.
- **install-hooks 사전 점검:** 다른 `core.hooksPath`·`.husky/`·`.pre-commit-config.yaml`이 있으면 멈춘다 (`--force`로 진행, 그 훅은 `.git/hooks/pre-commit.user`에서 직접 호출). 원래 있던 `.git/hooks/pre-commit`은 `pre-commit.user`로 옮겨 이어서 실행. 다른 저장소의 하위 폴더면 설치하지 않는다. `.cursor/hooks.json`·`.claude/settings.json`은 덮어쓰지 않고 우리 훅만 병합.
- **new-project를 이미 파일이 있는 폴더에:** `.gitignore`는 없는 줄만 추가, `AGENTS.md`·`CLAUDE.md`는 기존 규칙 유지 + 템플릿 규칙을 표시 구역으로 추가(백업), `README.md`·`.vscode/settings.json`·`.env.example`·`.cursorignore`는 유지, `.claude/settings.json`·`.cursor/hooks.json`은 백업 후 유지(install-hooks가 우리 훅만 병합), 나머지 겹치는 파일은 `.template-backup-<시각>/`에 백업 후 덮어씀. 예전 템플릿으로 만든 프로젝트면 `AGENTS.md`·`CLAUDE.md`에 직접 추가한 줄을 찾아 위쪽에 옮기고(템플릿 git 이력이 없으면 경고만), 제품에서 실행할 수 없는 템플릿용 `.github/workflows/verify.yml`은 백업 후 제거(직접 고친 파일은 두고 경고). 심볼릭 링크·폴더 밖 경로·같은 이름 폴더는 건드리지 않고 목록을 출력하며, git init·install-hooks·gate status 없이 종료 코드 1.
- **new-project의 git 범위:** 기본은 AI 규칙·스킬·계획을 커밋하고 게이트 상태·handoff·개인 설정은 제외 (`.gitignore.project`). `--local-only`면 `.gitignore.project-local`을 덧붙여 AI 파일 전체를 제외. 기존 `.gitignore` 줄은 지우지 않는다. 이유: `docs/decisions/003-commit-ai-rules.md`.
- **프로젝트 정보 구역:** `AGENTS.md`의 `project-info:start`~`end`는 프로젝트가 채운다. `new-project`를 다시 실행해도 그 내용을 새 템플릿 규칙 안에 그대로 옮긴다.
- **new-project가 복사하지 않는 것:** 템플릿 전용 파일(`README.md`, `.github/`, `scripts/_verify_phase_gate.py`, `new-project` 스크립트)과 빈 폴더. README·docs는 `.project-skeleton/` 빈 양식으로 시작.
- **gate on일 때 커밋·코드 잠금:** 커밋 미허용이면 `git commit`뿐 아니라 커밋을 만드는 git 명령(`merge`·`pull`·`cherry-pick`·`revert`·`rebase`·`am` 등)도 차단 (`.githooks/pre-merge-commit` 포함) (커밋을 만들지 않는 `--ff-only`·`--no-commit`·`--abort`는 허용). Review부터는 코드 쓰기 차단 — 고치려면 `advance implement`(검증 승인·커밋 허용 초기화) → 수정 → Verify → Review 다시. `next-phase`는 커밋하지 않은 변경이 있으면 멈춘다 (`--allow-dirty`로 진행).

## Setup

<!-- 실행 가능한 산출물이 생기면 실제 설치·환경변수 이름·로컬 실행 명령을 채운다. 추측 금지. secret 금지. -->

## Common Commands

앱 서버 없음. 게이트 상태: `./scripts/gate.sh status`. 템플릿 검증: `python3 scripts/_verify_phase_gate.py`.

## Testing

테스트 전략·구조·실행 명령은 `docs/testing.md`를 본다.
여기에는 개발 중 자주 쓰는 한두 개 명령만 적어도 된다.

Gate 자체 검증 (템플릿 유지보수):

```bash
python3 scripts/_verify_phase_gate.py
```

Windows: `python scripts/_verify_phase_gate.py`

## Contribution Notes

<!-- TODO: 브랜치·PR·리뷰에서 지켜야 할 프로젝트 관례 -->
