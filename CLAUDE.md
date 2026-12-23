# Claude Code Instructions

공통 원칙: `AGENTS.md`. 사람용 협업 가이드: `docs/ai/agent-workflow.md`.
템플릿: `TEMPLATE.md`.

## 답변 첫 줄 (항상)

코드·문서를 바꾸는 작업이면 **사용자에게 보이는 답변의 첫 줄**에 크기를 쓴다. 한 줄짜리 버그 수정도, 도구만 쓰고 마지막에 한 번 답할 때도 쓴다.

`크기: Small — <이유 한 줄>` (또는 `Medium` / `Large`. 새 제품은 킥오프 K1 끝에 쓴다)

## Workflow

- 기준: `delivery-phase` § Task size. **기본 Small/Medium.** Small → Implement→Verify (spawn 없음, Quality bar 유지) / Medium → 짧은 Explore·Plan 후 구현, 보안 1회 / 새 제품 → 킥오프 K1 질문 후 크기 확정: 작으면 **간이 킥오프**(설계+Plan 승인 1회) / Large → gate `on`(Agent가 실행) → K2 설계 합의 → K3 docs → K4 Phase Plan, **승인 전 구현 금지**. 애매하면 한 단계 위. 속도를 위해 테스트·직접 확인을 낮추지 않는다.
- Large Delivery Phase는 6단계: Explore→Document→Plan→Implement→Verify(+User Test Guide + **`senior-security` 1차 후 최종 재점검**)→Review(+ 마지막 Phase **`senior-security` branch 전체**). 단계는 건너뛰지 않되 **사람 승인은 필수 지점만**(K2 설계·K4 전체 계획·상세 Plan·직접 확인·Phase 마무리), 나머지는 묻지 않고 이어서 진행 (`delivery-phase` § 사람 승인 지점).
- **Stack(프론트·백·DB)은 K1이 아니라 구현 직전**에 사람이 번호로 고른다 (`delivery-phase` Stack pick). 선택지는 프로젝트·설계에 맞게 매번 다름. 미정이면 코드 금지. AI가 언어·DB를 침묵 선택하면 실패.
- Skills: `.claude/skills/` … gate enabled 시 **`approve-plan-body`** 후 코드, **`approve-verify`** 후 Review·커밋. 담당 산출물을 오케스트레이터가 대신 쓰면 실패.
- **Chat handoff:** `.claude/settings.json`의 `SessionStart` 훅이 `.cursor/handoff.md` 요약을 주입 (`install-hooks`가 Python 경로 설정). 같은 파일의 `PreToolUse` 훅이 게이트를 검사(`scripts/claude_hook.py`, 새 세션부터). Phase 경계의 새 세션은 **권장**(토큰 절약)이며, 같은 채팅에서 Start prompt로 이어가도 된다 (`guide.md` §0-5).
- Phase 0은 bootstrap 또는 제품 없이 Docs만 초기화할 때만. 제품 설명이면 킥오프 K1부터.
- 관련 파일·관련 docs만. docs 전체 읽기 금지. secret 출력 금지.
- 구현 후 관련 테스트. 실패 무시 금지.
- 보고: 단계 결과, docs, 검증, User Test Guide, 실행 가이드(실행 가능 시), 역할 기여(마지막 Phase), 리뷰, 남은 이슈.

## Bootstrap (Phase 0)

요청 시 코드 수정 없이: Discovery → docs 초안 → README 개요 → (필요 시) 전용 rules.
제품 아이디어가 있으면 킥오프 K1(질문)부터.

## Notes

`AGENTS.md` 우선. Docs/Rule 본문을 여기로 복사하지 않는다.
