# Testing Guide

이 저장소는 앱이 아니라 프로토콜 템플릿이다. 단위/E2E 앱 테스트는 없고, 게이트·훅·설치·스킬 복사·문서 정합성을 한 스크립트로 검증한다.

## Test Strategy

- 게이트 CLI, Cursor / Claude Code / Codex / Antigravity 훅, git pre-commit, `install-hooks`, `new-project`를 `_verify_phase_gate.py`가 검사한다.
- 전문 에이전트 spawn·채팅 선택 UI는 호스트 런타임에 의존하므로, 스크립트는 Skill·문서에 spawn / Isolation Pass / `senior-design` / AskQuestion 문구가 남아 있는지만 정적으로 본다.
- 앱 코드를 이 템플릿에 추가한 뒤에는 그 프로젝트의 테스트를 `docs/testing.md`에 다시 적는다. `new-project`는 새 폴더에 빈 양식을 넣는다.

## Test Structure

| 경로 | 역할 |
|------|------|
| `scripts/_verify_phase_gate.py` | 템플릿 전체 자동 검증 |
| `scripts/lib/phase_gate.py` | 게이트 판정 (훅·CLI·pre-commit 공통) |
| `.github/workflows/verify.yml` | CI에서 같은 검증 실행 |

## Running Tests

macOS / Linux / Git Bash:

```bash
python3 scripts/_verify_phase_gate.py
```

Windows:

```bat
python scripts/_verify_phase_gate.py
```

성공이면 마지막에 `ALL PASSED`와 `RESTORED gate`가 나온다. 스크립트는 검사 중 이 레포 게이트를 잠시 바꿨다가 **원래 상태로 되돌린다**. `RESTORED gate` JSON이 현재 상태다.

## Unit Tests

게이트 판정 함수는 `_verify_phase_gate.py` 안에서 assert로 검사한다. 별도 `tests/` 폴더는 없다.

## Integration Tests

같은 스크립트가 임시 git 레포에서 `install-hooks`와 `new-project`를 돌린다.

## E2E Tests

앱 E2E 없음. 호스트에서 채팅으로 Phase를 진행하는 확인은 `guide.md`의 직접 확인 절차를 따른다.

## Test Data

임시 디렉터리와 가짜 HOME만 사용한다. `.env` 실제 값은 쓰지 않는다.

## Coverage

강제 커버리지 기준 없음. `_verify_phase_gate.py`가 실패하면 완료로 보지 않는다.
