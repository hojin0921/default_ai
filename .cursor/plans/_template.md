# Plan: <!-- 짧은 제목 -->

<!-- 새 제품: 킥오프 K4에서 작성. 선행: K1 질문 → K2 전체 설계 합의 → K3 docs.
     기존 앱 Large: 영향 조사 뒤 이 파일 하나에 설계와 계획을 함께 쓴다 (`delivery-phase` § 기존 앱 Large). -->

## Goal

<!-- 무엇을 달성하는가 -->

## Scope

- In:
- Out:

## 기존 앱 변경 (기존 앱 Large만. 새 제품이면 이 절을 지운다)

- 지금 동작 → 바뀔 동작:
- 기존 기능 영향 (깨질 수 있는 화면·API·호출부):
- 데이터 (스키마 변경, 이미 있는 데이터를 옮기는 방법. 없으면 “데이터 변경 없음”):
- 되돌리는 방법 (코드 / 데이터 각각):
- 회귀 테스트 (그대로 동작해야 하는 것과 확인 방법):
- Stack (지금 코드의 값. 새 레이어가 필요하면 추천·대안):

## Task Size

Small | Medium | **Large**

## Must-have Features

<!-- 사용자가 꼭 넣겠다고 한 기능. Phase에 모두 매핑한다. -->

| Feature | Phase | Notes |
|---------|-------|-------|
| | | |

## 한눈 그림

<!-- 채팅에도 그대로 넣는다. 노드 제목은 짧게. 화살표 = 진행 순서·의존. -->

```mermaid
flowchart LR
  P1["Phase 1"] --> P2["Phase 2"]
  P2 --> P3["Phase 3"]
```

## Delivery Phases

<!--
Phase 0(bootstrap)과 별개. 제품 개발은 Phase 1부터.
각 Phase 진행 시 6단계(순서 고정):
1 Explore → 2 Document → 3 Plan(상세·승인) → 4 Implement → 5 Verify(+User Test Guide) → 6 Review → Human Verify
-->

### Phase 1 — <!-- 제목 -->

- Goal:
- In / Out:
- 6-step status:
  - [ ] 1 Explore
  - [ ] 2 Document
  - [ ] 3 Plan (상세) → Human approve
  - [ ] 4 Implement
  - [ ] 5 Verify (AI + **`senior-security` Phase diff** + User Test Guide)
  - [ ] 6 Review
  - [ ] (마지막 Phase만) Review: **`senior-security` branch 전체** (Phase가 하나뿐이고 branch에 다른 변경이 없으며 점검한 코드가 그대로면 생략)
  - [ ] Human Verify (직접 확인 1회) → 사람이 커밋
- Docs to update:
- Changes (files):
- 한눈 그림 (3단계 Plan에서 이 Phase 작업 순서 Mermaid를 채팅에도 넣음):
- AI Verify:
- 보안 점검 (`senior-security`) — 민감 변경: 예 / 아니오 (이유):
  - 1차:
  - 재점검:
  - 최종 재점검 (민감 변경만):
  - Verdict (최종):
- User Test Guide / 직접 확인 가이드:
  - 실행:
  - 확인:
  - 기대:
  - 실패 시 보고:
- 실행 가이드 (이 Phase 산출물을 켜는 법. 없으면 “실행 대상 없음”):
  - 준비:
  - 실행:
  - 접속:
- 역할 기여 (이 Phase에서 실제로 한 일. 안 쓴 역할은 “해당 없음”):
  - 기획:
  - 설계:
  - 디자인:
  - 개발:
  - QA:
  - 보안:
- Human Verify: [ ] 통과 (다음 Phase 전 필수)

### Phase 2 — <!-- 제목 -->

- Goal:
- In / Out:
- 6-step status:
  - [ ] 1 Explore
  - [ ] 2 Document (변경분만)
  - [ ] 3 Plan (상세) → Human approve
  - [ ] 4 Implement
  - [ ] 5 Verify (AI + **`senior-security` Phase diff** + User Test Guide)
  - [ ] 6 Review
  - [ ] (마지막 Phase만) Review: **`senior-security` branch 전체** (Phase가 하나뿐이고 branch에 다른 변경이 없으며 점검한 코드가 그대로면 생략)
  - [ ] Human Verify (직접 확인 1회) → 사람이 커밋
- Docs to update:
- Changes (files):
- 한눈 그림 (3단계 Plan에서 이 Phase 작업 순서 Mermaid를 채팅에도 넣음):
- AI Verify:
- 보안 점검 (`senior-security`) — 민감 변경: 예 / 아니오 (이유):
  - 1차:
  - 재점검:
  - 최종 재점검 (민감 변경만):
  - Verdict (최종):
- User Test Guide / 직접 확인 가이드:
  - 실행:
  - 확인:
  - 기대:
  - 실패 시 보고:
- 실행 가이드 (이 Phase 산출물을 켜는 법. 없으면 “실행 대상 없음”):
  - 준비:
  - 실행:
  - 접속:
- 역할 기여 (이 Phase에서 실제로 한 일. 안 쓴 역할은 “해당 없음”):
  - 기획:
  - 설계:
  - 디자인:
  - 개발:
  - QA:
  - 보안:
- Human Verify: [ ] 통과 (다음 Phase 전 필수)

<!-- 필요 시 Phase N 추가 -->

## 다음으로 넘길 내용

<!-- 사람 확인 메뉴를 내기 전에 이번 Phase 기준으로 새로 쓴다. 각 1–3줄. handoff와 새 세션 요약에 그대로 들어간다. 첫 줄에 `Phase N 기준`이라고 적는다. secret 금지. -->

- 정한 것:
- 남은 문제:
- 다음 할 일:

## Changes (전체 요약)

| File | Change | Why | Phase |
|------|--------|-----|-------|
| | | | |

## Steps

1. 킥오프 K1–K4 후 전체 Plan 승인
2. Phase 1: Explore → Document → Plan → (승인) Implement → Verify → Review → 사람 검수
3. 승인 후 Phase 2도 동일 6단계 …
4. 전체 마무리 Review

## 역할 기여 (전체)

<!-- 마지막 Phase에서 채팅에도 넣는다. 경로·근거만. 안 쓴 역할은 해당 없음. -->

| 역할 | 만든 것 | 어떻게 쓰이는지 |
|------|---------|-----------------|
| 시니어 기획 | | |
| 시니어 설계 | | |
| 시니어 디자인 | | |
| 시니어 개발 | | |
| 시니어 QA | | |

## Verification

- [ ] Phase마다 6단계 완료
- [ ] 관련 테스트 / typecheck / lint / build (해당 시)
- [ ] User Test Guide 제공 (Phase마다)
- [ ] 실행 가이드 제공 (실행 가능한 산출물 · 마지막 Phase 필수)
- [ ] 역할 기여 제공 (마지막 Phase · Plan + 채팅)
- [ ] docs 갱신 (Phase 2 Document)

## Risks

<!-- 보안, 데이터, 호환성, 되돌리기 어려움 -->

## Human Review

- [ ] 요구사항·범위·Must-have ↔ Phase 매핑 확인
- [ ] 아키텍처/보안/데이터 영향 수용
- [ ] 전체 Plan 승인 (Approved 전에 Agent는 Phase 구현 금지)
- [ ] 각 Phase: 상세 Plan 승인 + Human Verify (다음 Phase 전)

## Status

Draft | **Approved** | In Progress (Phase N · step K/6) | Done

<!-- 강제 검사 진실 원천은 Status가 아니라 .git/phase-gate.json (채팅 선택→./scripts/gate.sh) -->
