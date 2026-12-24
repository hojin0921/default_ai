# Project Instructions

모든 AI Agent 최소 공통 원칙. 프로젝트 지식은 `docs/`에 둔다.

## 파일을 고치기 전에 (항상 먼저)

1. **새 제품인지 먼저 본다.** 저장소에 앱 코드가 아직 없고(템플릿 파일과 빈 `src/`·`docs/` 양식뿐) 앱·웹페이지·도구를 만들어 달라는 요청이면 **새 제품**이다. "웹페이지 하나"처럼 작아도 "기능 추가"로 보지 않는다. 크기를 정하지 말고 `project-kickoff` Skill을 열어 K1부터 한다. 첫 줄은 `크기: 미정 — 새 제품이라 K1 끝에 정합니다`.
2. **크기를 정한다.** 요청의 종류로 정하고, 파일 수나 쉬운 정도로 낮추지 않는다.
   - **Small**: 이미 있는 동작을 바로잡기 — 버그, 문구, 설정값, 문서, 이름 변경.
   - **Medium**: 이미 있는 앱에 **없던 기능을 추가하기** — 명령·버튼·화면·API·옵션·파일 형식 등. 파일 하나, 몇 줄이어도 Medium.
   - **Large**: 여러 Phase, 또는 DB 스키마·로그인·아키텍처 변경. 이미 있는 앱이면 킥오프 없이 `delivery-phase` § 기존 앱 Large로 한다.
3. **Medium이면 이번 턴에는 코드를 쓰지 않는다.** `delivery-phase` Skill을 열고, 관련 코드를 읽고, 짧은 계획(바뀌는 동작·파일·정할 점·테스트)을 보여 준 뒤 `1. 이대로 진행 / 2. 수정 / 3. 보류`를 묻고 멈춘다. 승인받으면 구현 → QA·보안 점검 1회 → 결과 확인. 사람이 "묻지 말고 바로 해"라고 했을 때만 계획 승인을 생략한다(점검은 그대로).
4. **파일을 바꾸는 작업이면 답변의 첫 줄은 크기다.** 도구만 쓰고 마지막에 한 번 답할 때도 쓴다: `크기: Medium — <이유 한 줄>`. 질문·검토·조사처럼 파일을 바꾸지 않는 요청에는 쓰지 않는다.

## 프로젝트 정보

실행·테스트·코드 작성 전에 먼저 본다. 상세는 `docs/development.md`·`docs/testing.md`. 실제로 확인한 것만 적고 secret은 적지 않는다.

<!-- project-info:start -->
<!-- 이 구역은 프로젝트가 채운다. new-project를 다시 실행해도 그대로 남는다. -->
- 실행:
- 테스트:
- 코드 규칙:
- 배운 점:
<!-- project-info:end -->

## General

- 기존 코드를 먼저 이해한 후 수정한다. 최소 범위만 변경한다.
- 관련 없는 파일은 수정하지 않는다. 불필요한 리팩터링을 하지 않는다.
- 기존 패턴을 우선 재사용한다. 새 dependency는 필요성 확인 후에만 추가한다.

## Development Workflow

- 기준은 `delivery-phase` § Task size. **기본은 Small/Medium.** 버그·작은 변경은 Small(바로 구현·검증, spawn 없음, Quality bar는 유지). 기능 하나는 Medium(짧은 조사·Plan 후 구현, 보안 1회). 새 제품은 킥오프 K1 질문부터 하고 K1 끝에 크기를 정한다: 화면 1–2개·한 Phase·서버/로그인/스키마/외부 연동 없음이면 **간이 킥오프**(설계+Plan 한 번에 승인 1회), 아니면 Large: gate `on`(Agent가 실행) → K2 설계 합의 → K3 docs → K4 Phase Plan, 승인 전 구현 금지. **기존 앱 Large**는 영향 조사 → 설계+계획 한 파일 승인 1회 → 구현. 애매하면 한 단계 위. 속도를 위해 테스트·직접 확인·Quality bar를 낮추지 않는다.
- Large Delivery Phase(특히 Phase 1)는 6단계 고정: Explore→Document→Plan→Implement→Verify(+User Test Guide + **보안 1차 후 최종 재점검**)→Review(+ 마지막 Phase branch **동일 흐름**). 단계는 건너뛰지 않되 **사람 승인은 필수 지점에서만** 받는다: K2 설계 · K4 전체 계획 · Phase 상세 Plan · **Review 뒤 사람 확인 1회**(통과면 사람이 커밋하고 “다음”). 그 외(K1→K2, K3→K4, Explore→Document→Plan, Implement→Verify→Review)는 묻지 않고 이어간다 (기준: `delivery-phase` § 사람 승인 지점).
- **Stack(프론트·백·DB)은 설계와 함께** 사람이 정한다 (`delivery-phase` § Stack 결정). K1에서는 묻지 않고, 새 제품은 **K2 설계**(간이 킥오프는 계획)에 추천 조합과 대안 조합을 넣어 설계 승인 때 함께 고른다. 조합은 프로젝트에 맞게 매번 다르게 만든다. 미정이면 코드 금지. AI가 언어·DB를 침묵 선택하면 실패. 단, **이미 앱 코드가 있으면** 그 스택을 그대로 쓰고, 사람이 “네 제안대로”처럼 **맡기면** 추천 조합으로 정해 한 줄로 알리고 진행한다.
- Agent는 `gate.json` **직접** 수정 금지. 승인 지점의 `gate.sh`는 **사람 채팅 선택 후에만** 대행하고, 자동 구간의 `advance` 등은 단계가 끝나면 Agent가 바로 실행한다. 선택은 구조화 질문 도구(`AskQuestion` 등, 가능 시) 또는 한글 번호 텍스트. 터미널 직접 실행도 동등.
- 사람 확인을 통과하고 커밋한 뒤 사람이 “다음”이라고 하면 `./scripts/gate.sh next-phase`, 마지막 Phase라 “끝”이라고 하면 `./scripts/gate.sh off`를 실행한다 (Windows Agent는 `python scripts/_gate_cli.py`). 켜 둔 채 끝내면 다음 작은 수정이 막힌다.
- Skills: `.cursor/skills/` (Cursor), `.claude/skills/` (Claude Code), `.agents/skills/` (Codex·Antigravity). 워크플로 3 + 시니어 역할 6. **세 경로 내용을 같게 유지**한다. Hooks: `.cursor/hooks.json` (Cursor), `.claude/settings.json` (Claude Code), `.codex/hooks.json` (Codex), `.agents/hooks.json` (Antigravity). Large 강제 검사 원본은 `.git/phase-gate.json` 미러이고 `.cursor/gate.json`은 보기용이다.
- **Chat handoff:** `next-phase` / `approve-plan` → `.cursor/handoff.md`. Phase 경계의 새 세션은 **권장**(토큰 절약)이며, 같은 채팅에서 Start prompt로 이어가도 된다. 새 세션 시작 시 handoff가 있으면 **먼저** `.cursor/handoff.md`와 `.cursor/gate.json`을 읽고 delivery-phase Skill대로 이어간다 (네 도구 모두 SessionStart 훅이 요약을 넣는다. 훅이 안 돌았으면 직접 읽는다).
- Delivery 단계마다 오케스트레이터가 해당 **전문 에이전트**를 띄운다 (`delivery-phase` Role map). **담당 산출물 대체 금지.** Large Verify(코드 Phase): **`senior-qa` ∥ 보안 1차(병렬) → (통과면 최종 재점검 | 보류면 수정·재점검 후 최종 재점검)**. 1차 통과 뒤 2차 확인 스캔은 생략. **최종 재점검**은 같은 범위를 처음부터 다시 스캔한다. **최종 재점검 `통과` 전** `approve-verify` 금지. 마지막 Phase Review: branch scope 동일. gate enabled 시 단계 순서를 건너뛰거나 필수 승인(`approve-plan-body`·`approve-verify` 등)이 없으면 advance·코드·커밋 **차단**. 사용자 명시 호출 시 그 에이전트만. Quality bar는 `senior-*` Skill. Small/Medium은 Role map 전체 spawn을 하지 않는다.
- Phase 0은 bootstrap 요청, 또는 제품 없이 Docs만 초기화할 때만. 제품 설명이면 킥오프 K1부터. 일반 작업은 Docs TODO로 막지 않는다.
- 관련 Docs·코드만 본다. docs 전체·프로젝트 전체를 읽지 않는다.
- 구현 후 관련 테스트를 실행한다. 실패를 무시·삭제·우회하지 않는다.
- 실행 가능한 산출물이 있으면 **실행 가이드**(준비·실행·접속)를 채팅과 README/`docs/development.md`에 남긴다.
- 작업을 마칠 때 `delivery-phase` § 마무리 기록을 따른다: 실행·테스트 명령이 바뀌었으면 § 프로젝트 정보를 고치고, 다음에도 쓸 배운 점이 있으면 최대 2줄을 제안해 사람이 좋다고 하면 적는다.
- 마지막 Phase면 **역할 기여**(시니어 역할별 만든 것·어떻게 쓰이는지)를 채팅과 Phase Plan에 남긴다.

## Safety

- 사용자 변경사항을 임의로 되돌리지 않는다.
- secret/`.env` 실제 값을 코드·로그·채팅에 넣지 않는다.
- 파괴적 작업(삭제, DB/migration, dependency)은 주의한다.
- 커밋·푸시·배포는 사용자가 요청할 때만 한다.
- 제품·아키텍처·보안의 최종 판단을 대신하지 않는다.
