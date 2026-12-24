# Claude Code Instructions

공통 원칙: `AGENTS.md`. 사람용 협업 가이드: `docs/ai/agent-workflow.md`.
템플릿: `TEMPLATE.md`.
**실행·테스트 명령과 코드 규칙은 `AGENTS.md` § 프로젝트 정보를 먼저 읽는다.**

## 파일을 고치기 전에 (항상 먼저)

1. **새 제품인지 먼저 본다.** 저장소에 앱 코드가 아직 없고(템플릿 파일과 빈 `src/`·`docs/` 양식뿐) 앱·웹페이지·도구를 만들어 달라는 요청이면 **새 제품**이다. "웹페이지 하나"처럼 작아도 "기능 추가"로 보지 않는다. 크기를 정하지 말고 `project-kickoff` Skill을 열어 K1부터 한다. 첫 줄은 `크기: 미정 — 새 제품이라 K1 끝에 정합니다`.
2. **크기를 정한다.** 요청의 종류로 정하고, 파일 수나 쉬운 정도로 낮추지 않는다.
   - **Small**: 이미 있는 동작을 바로잡기 — 버그, 문구, 설정값, 문서, 이름 변경.
   - **Medium**: 이미 있는 앱에 **없던 기능을 추가하기** — 명령·버튼·화면·API·옵션·파일 형식 등. 파일 하나, 몇 줄이어도 Medium.
   - **Large**: 여러 Phase, 또는 DB 스키마·로그인·아키텍처 변경. 이미 있는 앱이면 킥오프 없이 `delivery-phase` § 기존 앱 Large로 한다.
3. **Medium이면 이번 턴에는 코드를 쓰지 않는다.** `delivery-phase` Skill을 열고, 관련 코드를 읽고, 짧은 계획(바뀌는 동작·파일·정할 점·테스트)을 보여 준 뒤 `1. 이대로 진행 / 2. 수정 / 3. 보류`를 묻고 멈춘다. 승인받으면 구현 → QA·보안 점검 1회 → 결과 확인. 사람이 "묻지 말고 바로 해"라고 했을 때만 계획 승인을 생략한다(점검은 그대로).
4. **파일을 바꾸는 작업이면 답변의 첫 줄은 크기다.** 도구만 쓰고 마지막에 한 번 답할 때도 쓴다: `크기: Medium — <이유 한 줄>`. 질문·검토·조사처럼 파일을 바꾸지 않는 요청에는 쓰지 않는다.

## Workflow

- 기준: `delivery-phase` § Task size. **기본 Small/Medium.** Small → Implement→Verify (spawn 없음, Quality bar 유지) / Medium → 짧은 Explore·Plan 후 구현, 보안 1회 / 새 제품 → 킥오프 K1 질문 후 크기 확정: 작으면 **간이 킥오프**(설계+Plan 승인 1회) / Large → gate `on`(Agent가 실행) → K2 설계 합의 → K3 docs → K4 Phase Plan, **승인 전 구현 금지** / 기존 앱 Large → 영향 조사 → 설계+계획 승인 1회 → 구현. 애매하면 한 단계 위. 속도를 위해 테스트·직접 확인을 낮추지 않는다.
- Large Delivery Phase는 6단계: Explore→Document→Plan→Implement→Verify(+User Test Guide + **`senior-security` 1차 후 최종 재점검**)→Review(+ 마지막 Phase **`senior-security` branch 전체**). 단계는 건너뛰지 않되 **사람 승인은 필수 지점만**(K2 설계·K4 전체 계획·상세 Plan·Review 뒤 사람 확인 1회), 나머지는 묻지 않고 이어서 진행 (`delivery-phase` § 사람 승인 지점).
- **Stack(프론트·백·DB)은 설계와 함께** 사람이 정한다 (`delivery-phase` § Stack 결정). K1에서는 묻지 않고, 새 제품은 **K2 설계**(간이 킥오프는 계획)에 추천 조합과 대안 조합을 넣어 설계 승인 때 함께 고른다. 조합은 프로젝트에 맞게 매번 다르게 만든다. 미정이면 코드 금지. AI가 언어·DB를 침묵 선택하면 실패. 단, **이미 앱 코드가 있으면** 그 스택을 그대로 쓰고, 사람이 “네 제안대로”처럼 **맡기면** 추천 조합으로 정해 한 줄로 알리고 진행한다.
- 사람 확인을 통과하고 커밋한 뒤 사람이 “다음”이라고 하면 `./scripts/gate.sh next-phase`, 마지막 Phase라 “끝”이라고 하면 `./scripts/gate.sh off`를 실행한다 (Windows Agent는 `python scripts/_gate_cli.py`). 켜 둔 채 끝내면 다음 작은 수정이 막힌다.
- Skills: `.claude/skills/` … gate enabled 시 **`approve-plan-body`** 후 코드, Review 뒤 사람이 확인하면 **`approve-verify`** 후 커밋. 담당 산출물을 오케스트레이터가 대신 쓰면 실패.
- **Chat handoff:** `.claude/settings.json`의 `SessionStart` 훅이 `.cursor/handoff.md` 요약을 주입 (`install-hooks`가 Python 경로 설정). 같은 파일의 `PreToolUse` 훅이 게이트를 검사(`scripts/claude_hook.py`, 새 세션부터). Phase 경계의 새 세션은 **권장**(토큰 절약)이며, 같은 채팅에서 Start prompt로 이어가도 된다 (`guide.md` §0-5).
- Phase 0은 bootstrap 또는 제품 없이 Docs만 초기화할 때만. 제품 설명이면 킥오프 K1부터.
- 관련 파일·관련 docs만. docs 전체 읽기 금지. secret 출력 금지.
- 구현 후 관련 테스트. 실패 무시 금지.
- 작업을 마칠 때 `delivery-phase` § 마무리 기록: `AGENTS.md` § 프로젝트 정보의 명령을 맞추고, 다음에도 쓸 배운 점이 있으면 최대 2줄을 제안한다.
- 보고: 단계 결과, docs, 검증, User Test Guide, 실행 가이드(실행 가능 시), 역할 기여(마지막 Phase), 리뷰, 남은 이슈.

## Bootstrap (Phase 0)

요청 시 코드 수정 없이: Discovery → docs 초안 → README 개요 → (필요 시) 전용 rules.
제품 아이디어가 있으면 킥오프 K1(질문)부터.

## Notes

`AGENTS.md` 우선. Docs/Rule 본문을 여기로 복사하지 않는다.
