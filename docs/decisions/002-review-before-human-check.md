# ADR-002: Review 뒤 사람 확인 1회 · Stack은 설계와 함께 · 기존 앱 Large

## Status

Accepted (2026-12-24)

## Context

- 사람이 Review 전에 직접 확인했다. Review에서 문제가 나오면 고친 뒤 검증과 사람 확인을 다시 해야 했다.
- 언어·DB를 상세 Plan 승인 뒤에 골랐다. 파일 목록과 테스트가 이미 들어간 계획이 선택에 따라 틀어질 수 있었다.
- 이미 있는 앱의 스키마·로그인 변경도 Large인데, Large 절차는 새 제품 킥오프를 전제로 했다.
- `gate.sh on`이 이전 작업의 phase 번호를 그대로 두어, 새 작업이 Phase 4 같은 번호에서 시작했다.

## Decision

- Phase 순서: Implement → Verify(QA ∥ 보안) → Review → **사람 확인 1회** → 사람이 커밋 → “다음” → `next-phase`.
- `advance review`는 승인 없이 되고, `approve-verify`는 step `review`(또는 `human_verify`)에서만 된다.
- Review부터 코드 쓰기를 막는다. 고치려면 `advance implement`로 돌아가 Verify와 Review를 다시 거친다.
- Stack은 K2 설계(간이 킥오프는 계획)에서 추천 조합과 대안 조합으로 함께 승인한다. 이미 코드가 있으면 그 스택을 쓴다.
- 기존 앱 Large: 킥오프 없이 영향 조사 → 설계+계획 한 파일 → 승인 1회. 이 승인으로 `approve-design`부터 `advance implement`까지 차례로 실행한다. 게이트에 새 상태는 만들지 않는다.
- `on`은 Phase 1부터 시작한다. 꺼 둔 프로젝트를 이어서 할 때는 `on <번호>`.
- 커밋은 계속 사람이 한다. `next-phase`는 커밋하지 않은 변경이 있으면 멈추고, 사람이 고르면 `--allow-dirty`로 진행한다.

## Alternatives

- 사람 확인을 Verify에 두고 Review만 앞당기기: 확인과 마무리 승인이 그대로 두 번 남는다.
- AI가 커밋하고 다음 Phase로 진행: 멈춤은 줄지만 “커밋은 사람이 직접” 원칙이 바뀐다.
- 기존 앱 Large용 게이트 상태 추가: 기존 명령을 차례로 실행하면 되어 필요 없다.

## Consequences

- Phase마다 사람이 판단하는 지점이 3번에서 2번(상세 Plan, 사람 확인)으로 줄고, 커밋한 뒤 “다음”이라고 말하는 순간이 하나 있다.
- 예전 순서로 step `verify`에서 사람 승인을 기다리던 프로젝트는 `advance review`를 먼저 하면 이어진다. 이미 `approve-verify`까지 한 상태는 그대로 `advance review` → `next-phase`가 된다.
- Stack이 미정인 채 승인된 예전 계획은 구현 직전에 한 번 묻는다.
