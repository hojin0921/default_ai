---
name: delivery-phase
description: >-
  Runs one Delivery Phase sized by task: Small (Implement→Verify), Medium
  (short Explore/Plan→Implement→Verify), Large (fixed 6 steps Explore→Document→
  Plan→Implement→Verify→Review) with User Test Guide. Use when the user approves
  a plan, asks to start or continue a Phase or task, advance a step, or says
  explore / document / plan / implement / verify / review.
---

# Delivery Phase (6 steps)

## Instructions

Work **only the current Phase** and **only the current step**. Do not start the next Phase until **Human Verify** (사람 확인: one check per Phase, after Review).

At the start of each reply for this Phase work, state the active role line, e.g.
`역할: 시니어 설계` (orchestrator: which specialist you launched).

You are the **orchestrator**. Do **not** write specialist artifacts yourself (Small 예외: 아래 Task size).

### Task size (먼저 판정 · 원문은 여기)

파일을 바꾸는 작업이면 첫 응답에 `크기: Small | Medium | Large — <이유 한 줄>`을 쓴다. 질문·검토·조사처럼 파일을 바꾸지 않는 요청에는 쓰지 않는다. 사람이 바꾸면 그 크기를 따른다. **기본은 Small/Medium.** 이미 있는 동작을 바로잡으면 Small, **없던 기능(명령·버튼·화면·API·옵션·파일 형식)을 추가하면 파일 하나여도 Medium**. **앱 코드가 아직 없는 저장소**에서 앱·웹페이지·도구를 만들어 달라는 요청은 작아도 “기능 추가”가 아니라 **새 제품**이다: 이 Skill로 계획을 쓰지 말고 `project-kickoff`를 열어 K1부터 하고, K1 끝에 크기를 정한다. 작으면 **간이 킥오프**(Medium, 아래), 여러 Phase·서버·스키마/auth/아키텍처면 Large. **이미 있는 앱**의 스키마·로그인·아키텍처 변경이나 여러 Phase 작업은 킥오프 없이 **기존 앱 Large**(아래)로 한다. **애매하면 한 단계 위.** 속도를 위해 크기를 낮추지 않는다. 아래 표가 크기별 단계·에이전트·보안·승인의 **유일한 기준**이다. 다른 문서(AGENTS.md, CLAUDE.md, guide.md 등)는 이 표를 요약만 한다.

| | **Small** | **Medium** | **Large** (새 제품 킥오프 · 기존 앱 Large) |
|---|---|---|---|
| 기준 | 이미 있는 동작을 바로잡기: 버그·문구·설정값·문서·이름 변경. 파일 수로 정하지 않는다. 새 기능·새 dependency·스키마·auth·공개 API 변경 없음 | 새 기능 하나 (파일 수와 무관). 영향 범위가 한 모듈/화면 안. 또는 **작은 새 제품** (간이 킥오프) | 여러 Phase가 필요한 새 제품·여러 기능, 또는 스키마·auth·아키텍처 변경 |
| 단계 | Implement → Verify | Explore(짧게) → Plan(짧게) → Implement → Verify | 6단계 전부 (아래 Role map) |
| 에이전트 | spawn 없음. 오케스트레이터가 `senior-dev` → `senior-qa` Skill 기준으로 직접 수행 | `senior-architect`(Explore+짧은 Plan) → (UI면 `senior-design` 짧은 스펙) → `senior-dev` → `senior-qa` ∥ `senior-security` **병렬** | Role map 그대로 |
| PM 설계 검수 | 없음 | 없음 (사람이 Plan 확인) | 필수 |
| 보안 | 보안 민감 변경(auth·secret·입력 처리·파일/쉘·dependency·설정)일 때만 `senior-security` **1회** | `senior-security` **1회**. 보류면 `senior-dev` 수정 → 재점검 1회 | 1차 → 최종 재점검. 보류면 수정·재점검 후 최종. **2차 확인 스캔 없음** (§ Security review) |
| Review 단계 | 없음 | 없음 | 있음 |
| 사람 승인 | 결과 확인 1회 | Plan 1회 + 결과 확인 1회 | 아래 **사람 승인 지점**만 |
| gate | `off` 권장 | `off` 권장 | `on` (Agent가 켠다. 새 제품은 K1 끝, 기존 앱은 크기를 알린 직후) |

- **간이 킥오프 (작은 새 제품 = Medium):** 화면 1–2개, 한 Phase로 끝남, 서버·로그인·DB 스키마·외부 연동(결제 등) 없음을 **모두** 만족할 때. K1 질문은 그대로 하고, 설계와 Plan을 한 파일로 합쳐 **승인 1회**, 결과 확인 1회. 절차: `project-kickoff` § 간이 킥오프. 하나라도 아니면 Large.
- **Medium 순서:** ① 관련 코드를 읽고 짧은 계획(바뀌는 동작·파일·정할 점·테스트, 새로 정할 언어·DB가 있으면 `제안 Stack`)을 답변에 보여 준다 → ② `1. 이대로 진행 / 2. 수정 / 3. 보류`를 묻고 **그 턴을 끝낸다** (코드 없음) → ③ 승인 후 `docs/architecture.md`의 Stack 세 줄이 **미정**이면 오케스트레이터가 승인된 계획의 값으로 먼저 채우고(§ Stack 결정) `senior-dev` 구현 → ④ `senior-qa` ∥ `senior-security` 1회 → ⑤ 직접 확인 가이드와 결과 확인. gate가 꺼져 있어도 같다. 사람이 "묻지 말고 바로 해"라고 하면 ②만 생략한다.
- **승격:** 작업 중 기준을 넘으면(없던 기능이나 새 dependency가 필요함, auth·스키마 변경 발견 등) 멈추고 `크기 올림: Small → Medium — <이유>`를 알린 뒤 사람이 고르게 한다. 몰래 키우거나 줄이지 않는다.
- **품질 바닥:** 크기와 무관하게 해당 `senior-*` **Quality bar**를 지킨다. Small은 spawn만 생략하고, `senior-dev` → `senior-qa` 기준으로 구현·검증한다. Medium UI는 `senior-design` 짧은 스펙 없이 시각을 만들지 않는다. Small이 레이아웃·색·컴포넌트를 바꾸면 Medium으로 올린다.
- **공통 유지:** Stack 결정(계획 승인과 함께, 첫 앱 코드 전), 관련 테스트 실행, 직접 확인 가이드, secret 금지는 크기와 무관하게 지킨다. 테스트 실패를 무시·삭제·우회하지 않는다.
- gate `on`이면 크기와 무관하게 게이트 훅(단계 순서, Plan·사람 확인 승인)이 적용된다. gate `on`인 Small/Medium은 Verify가 끝나면 Review 에이전트 없이 `advance review`만 실행하고 사람 확인 메뉴를 낸다 (`approve-verify`는 step `review`에서만 된다). Small/Medium을 빠르게 하려면 사람이 `gate.sh off`를 고른다. 켜는 쪽은 Large일 때 Agent가 묻지 않고 한다 (이미 켜져 진행 중이면 먼저 묻는다: `project-kickoff` § 크기 확정).
- Small/Medium의 직접 확인 가이드는 짧게(실행·확인·기대 3줄)도 된다. 관찰 가능한 기대 결과는 남긴다.

### 기존 앱 Large (킥오프 없음)

앱 코드가 이미 있고 DB 스키마·로그인·아키텍처를 바꾸거나 여러 Phase가 필요한 작업. `project-kickoff`를 열지 않는다 (K1 질문·K2·K3·K4 없음). 단계·에이전트·보안은 Large 그대로이고, 앞부분의 승인만 하나로 합친다.

1. `크기: Large — 기존 앱의 <무엇> 변경`을 알리고 `./scripts/gate.sh status`를 본다. 꺼져 있으면 `./scripts/gate.sh on` (Phase 1부터. 승인이 아니라 잠금이라 묻지 않는다). 이미 켜져 있고 다른 작업이 진행 중이면 `on` 하지 말고 이어갈지 새로 시작할지 묻는다.
2. **영향 조사:** `senior-architect`(관련 코드·데이터·호출부·영향 범위) → `senior-pm` 설계 검수 (§ Explore design review). 요구에 구멍이 있으면 질문은 한 번에 하나.
3. **설계+계획 한 파일** `.cursor/plans/<short-name>.md`: `senior-pm`이 `senior-architect` 산출물로 쓴다 (UI가 바뀌면 `senior-design` 스펙도). 반드시 들어갈 것:
   - 목표·In/Out, 지금 동작 → 바뀔 동작
   - **기존 기능 영향:** 깨질 수 있는 화면·API·호출부
   - **데이터:** 스키마 변경, 이미 있는 데이터를 옮기는 방법 (없으면 “데이터 변경 없음”)
   - **되돌리는 방법:** 배포 뒤 문제가 생겼을 때 코드와 데이터를 각각 어떻게 되돌리는지. 되돌릴 수 없으면 그렇게 적는다
   - **회귀 테스트:** 그대로 동작해야 하는 것과 확인 방법
   - Stack: 지금 코드의 값. 없던 레이어가 필요하면 추천과 대안 (§ Stack 결정)
   - Phase 나누기. Phase 1은 파일·순서·테스트·직접 확인 가이드 초안까지 상세히. 한 Phase로 끝나면 나누지 않는다
4. **승인 1회:** 한눈 그림 + 지금 볼 곳 뒤에 `1. 이대로 진행해 주세요 / 2. 수정해 주세요 / 3. 지금은 보류할게요`를 묻고 멈춘다. 이 승인은 전체 설계·전체 계획·Phase 1 상세 계획(디자인 스펙 포함)을 함께 승인하는 것이다.
5. 1번이면 아래를 **순서대로** 실행하고 구현을 시작한다. 하나라도 실패하면 멈추고 알린다.
   `approve-design` → `approve-plan` → `advance document` → (`docs/architecture.md` 등에 합의한 변경을 짧게 반영) → `advance plan` → `phase-ui true|false` → `approve-plan-body` → (UI면) `approve-design-spec` → `advance implement`
6. 이후는 Large와 같다: Implement → Verify → Review → 사람 확인 1회. Phase가 더 있으면 Phase 2부터 Explore → Document → 상세 Plan 승인을 거친다.

운영 데이터에 migration을 직접 실행하지 않는다. 로컬·테스트 데이터로 확인하고, 운영 실행은 사람이 한다.

### 사람 승인 지점 (원문은 여기)

사람 승인은 **되돌리기 어렵거나 사람만 판단할 수 있는 곳**에만 둔다. 나머지는 묻지 않고 **같은 턴에서 바로 다음 단계로** 간다. 다른 문서는 이 표를 요약만 한다.

| 지점 | 승인 | 이유 / 다음 |
|------|------|-------------|
| K1 이해 요약 → 크기 확정·gate `on` → K2 | 자동 | 바로 이어지는 K2 설계에서 확인한다 |
| **K2 전체 설계** (Stack 포함) | **필수** `approve-design` | 무엇을 무엇으로 만들지 정한다 |
| K3 docs → K4 | 자동 (`kickoff phase_plan`) | 합의한 설계를 옮겨 적는 일이다 |
| **K4 전체 Phase Plan** | **필수** `approve-plan` | 범위와 순서를 정한다 |
| Explore → Document → Plan | 자동 (`advance document` → `advance plan`) | 코드를 바꾸지 않는다. Plan 승인 때 함께 본다 |
| **기존 앱 Large의 설계+계획** | **필수** (1회로 K2·K4·Phase 1 상세 Plan을 함께) | § 기존 앱 Large |
| **Phase 상세 Plan** (UI면 디자인 스펙 포함) | **필수** `approve-plan-body` … | 코드를 쓰기 직전이다 |
| Implement → Verify → Review | 자동 (`advance verify` → `advance review`) | 사람이 보기 전에 AI가 찾을 수 있는 문제를 먼저 찾아 고친다 |
| **사람 확인** (Review 뒤 1회) | **필수** `approve-verify` → `allow-commit` | 써 본 결과는 사람만 안다. Phase 마무리도 겸한다 |
| 사람이 커밋 → 다음 Phase | 사람이 “다음”이라고 하면 `next-phase` | `next-phase`가 커밋을 다시 잠그므로 그 전에 사람이 커밋한다. 커밋할 변경이 없으면 멈추지 않는다 |

**자동 구간에서도 멈추고 묻는 경우:** PM 설계 검수 **보완 필요** 질문 · 승인된 설계·계획에 없는 Stack 결정이 필요할 때 · 크기 올림 · 합의한 설계나 Phase Plan의 범위를 바꿔야 할 때 · 보안 수정 2회 후에도 보류 · Review에서 나온 문제를 2회 고쳐도 남을 때 · 테스트 실패를 해결하지 못할 때 · 삭제·migration·새 dependency 등 파괴적이거나 승인된 Plan에 없는 작업.

자동 구간의 규칙: 단계 자체는 건너뛰지 않는다(산출물·전문 에이전트·Quality bar 그대로). 단계가 끝날 때마다 `✔ Explore 완료 → Document 진행`처럼 한 줄로 알리고 선택 UI는 내지 않는다. 사람이 도중에 멈춤·수정을 말하면 그것을 따른다.

이하 Role map·Explore design review·Security review(1차→최종 재점검)·Specialist gate map은 **Large** 기준이다.

### Role map (launch this agent)

| Step | Launch (sequential if several) | Skill Quality bar |
|------|--------------------------------|-------------------|
| 1 Explore | `senior-architect` then `senior-pm` | both |
| 2 Document | `senior-architect` or `senior-pm` (doc type) | matching skill |
| 3 Plan | `senior-pm` then, if UI, `senior-design` | `senior-pm`, `senior-design` |
| 4 Implement | `senior-dev` | `senior-dev` (사람 고른 Stack + design spec if UI) |
| 5 Verify | `senior-qa` ∥ (code Phase) `senior-security` 1차 **병렬** | `senior-qa`, `senior-security` |
| 6 Review | `senior-qa` then `senior-architect` then (last Phase) `senior-security` | all |

### Specialist launch (required)

1. Pick agent(s) from the Role map (or user override). Several → **sequential** (예외: Verify의 `senior-qa`와 `senior-security` 1차는 **병렬**).
2. Launch with the host adapter:
   - **Cursor:** custom subagent / Task `subagent_type` = agent `name` (`.cursor/agents/<name>.md`)
   - **Claude Code:** `.claude/agents/<name>.md`
   - **Codex:** spawn `.codex/agents/<name>`
   - **Antigravity:** `invoke_subagent` (`.agents/agents/<name>.md`)
3. **입력 패키지** (자식은 대화 이력이 없음): current step, In/Out, paths to related docs/plans, previous specialist artifacts, **Stack (Frontend / Backend / Database)** when implementing. No `.env` secrets.  
   For **`senior-security`**: add **scope** + **round** (`1차` | `재점검` | `최종 재점검`) + prior findings when re-scanning. Phase diff at Verify; branch at last Review. Large에서 1차 `통과`면 2차 확인 스캔 없이 **최종 재점검**으로 간다.
4. If spawn API is missing: **Isolation Pass** — `▶ 전문 에이전트 시작: 시니어 ○○` then follow **only** that skill, then `▶ 전문 에이전트 종료`. Do not mix other roles in that block.
5. After specialists return: at a **사람 승인 지점**, 한눈 그림 (when required), 지금 볼 곳, AskQuestion, and run the approval `gate.sh` commands only after an explicit human choice this turn. Elsewhere: one-line progress note, run the automatic `gate.sh` command, continue.

Fail: writing plan body, visual spec, app code, or UTG as the orchestrator without launching the specialist (or Isolation Pass).

### Mandatory specialist ownership (Large · 건너뛰기 금지)

오케스트레이터는 **Role map의 담당 에이전트만** 해당 산출물을 쓴다. spawn이 없어도 **Isolation Pass**로 동일 역할을 수행한다. “빠르게” 한 에이전트가 기획·디자인·개발·QA를 섞으면 **실패**.

| 산출물 | 담당 (필수) | 오케스트레이터 직접 작성 |
|--------|-------------|-------------------------|
| Explore·구조·영향 범위 (초안) | `senior-architect` | 금지 |
| **Explore 설계 검수** (요구·범위 대조 · 보완 질문) | **`senior-pm`** (**필수**) | **금지** |
| Explore **설계 보완** (PM·사람 답 반영 delta) | `senior-architect` | 금지 |
| Plan 본문·In/Out·Phase Goal | `senior-pm` | 금지 |
| **UI 시각 스펙** (레이아웃·타이포·색·컴포넌트·상태) | **`senior-design`** (UI Phase **필수**) | **금지** |
| 앱 코드·CSS·컴포넌트 구현 | `senior-dev` | 금지 |
| 테스트·직접 확인 가이드 | `senior-qa` | 금지 |
| **보안 점검·재점검** (1차→최종, 보류면 재점검→최종) | **`senior-security`** (코드 Phase **필수**) | **금지** |
| **보안 수정** (Verify 보류 findings) | `senior-dev` | 금지 |
| Verify/Review 아키텍처 점검 | `senior-architect` | 금지 |

**UI Phase 판별:** 이 Phase In/Out에 화면·레이아웃·CSS·컴포넌트·사용자 입력 UI가 있으면 UI Phase. API-only·CLI·배치만이면 UI 아님.

**Plan (3단계) — UI Phase일 때 (필수 순서):**

1. `./scripts/gate.sh phase-ui true` (gate enabled일 때)
2. Launch `senior-pm` → Plan 본문
3. Launch `senior-design` → **시각 스펙** (Plan의 `## Design spec` 절 또는 `.cursor/plans/<phase>-design-spec.md`). `역할: 시니어 디자인` 블록 필수.
4. 사람 승인 메뉴 전: 디자인 스펙이 없으면 Implement 선택 UI를 **내지 않는다**.

**Plan — UI 없을 때:** `./scripts/gate.sh phase-ui false`. `senior-design` 생략.

**Implement 승인 (`guide.md` §4-2 ③):** gate enabled일 때 순서 고정:  
`approve-plan-body` → (UI면 `phase-ui true` + `senior-design` + `approve-design-spec`) → `advance implement` → **`senior-dev` only**. Stack은 K2나 이 Plan에서 이미 정해져 있어야 한다.

**Small/Medium:** § Task size 표를 따른다 (Small은 spawn 없음, Medium은 표의 에이전트만). gate `on`이면 동일한 승인 지점 적용.

**Anti-pattern (실패 · Large):** CreatePlan 후 바로 `src/` 작성. Explore/Document/Plan·전문 에이전트·필수 승인 생략. 자동 구간에서 불필요하게 승인을 물음. **Explore에서 architect만 하고 PM 설계 검수 생략.** **코드 Phase Verify에서 `senior-security` 생략.**

### Explore design review (required · PM after architect)

Explore는 **설계 초안 → PM 검수** 순서. 오케스트레이터가 설계 검수를 대신 쓰면 **실패**.

```mermaid
flowchart TB
  A[senior-architect · Explore 초안] --> PM[senior-pm · 설계 검수]
  PM --> V{verdict}
  V -->|설계 충분| OK[한눈 그림 · Document로 자동 진행]
  V -->|보완 필요| Q[설계 보완 질문 · 사람]
  Q --> ANS[사람 답]
  ANS --> AD[senior-architect · 설계 보완 delta]
  AD --> PM2[senior-pm · 재검수]
  PM2 --> V
```

| verdict | 다음 |
|---------|------|
| **설계 충분** | Explore **한눈 그림** + 승인 없이 `advance document` |
| **보완 필요** | **설계 보완 질문** 1개(한 메시지) → 사람 답 → **`senior-architect` delta** → **PM 재검수** |

- PM 검수 기준: 이 Phase Goal/In/Out, Phase Plan·`docs/product.md`·`docs/architecture.md`, must-have·수락 기준, 빈/에러·auth/data·Out.
- **보완 필요**면 gaps를 표로 남기고 **질문 하나**만 (K1과 동일 — 목록 덤프 금지).
- 보완 루프 **최대 2회**. 이후에도 보완 필요면 사람이 수정 / 이대로 진행 / 보류를 고른다.
- **알림:** PM 검수 전 `## 설계 검수 시작` · 후 `## 설계 검수 완료` (verdict). 보완 질문 전 `## 설계 보완 질문`.

### Security review (required · `senior-security`)

코드·설정이 바뀐 Delivery Phase마다 **시니어 보안**이 점검한다. 오케스트레이터가 대신 쓰면 **실패**.  
**(Large)** **`approve-verify` / Human Verify 전** 1차 이후 **최종 재점검 통과**해야 한다. 1차만 통과하고 최종 재점검을 빼면 **실패**. 1차 `통과` 뒤 같은 범위 **2차 확인 스캔은 하지 않는다**.

| 시점 | Diff scope | Skip |
|------|------------|------|
| **5 Verify** (매 코드 Phase, Review 전) | Phase diff | docs-only · 코드·설정 변경 없음 |
| **6 Review** (마지막 Phase, 사람 확인 전) | branch 전체 | 앱 코드 없을 때만 |

#### 1차 → 최종 재점검 (Large 필수 · 두 경로)

```mermaid
flowchart TB
  Q[senior-qa ∥ 1차 점검 · 병렬] --> R1[1차 점검 결과]
  R1 --> V1{1차 verdict}
  V1 -->|보류| FIX[senior-dev 보안 수정]
  FIX --> RR[재점검]
  RR --> VR{재점검 verdict}
  VR -->|보류| FIX
  VR -->|통과| FINAL[최종 재점검]
  V1 -->|통과| FINAL
  FINAL --> VF{최종 재점검 verdict}
  VF -->|보류| FIX
  VF -->|통과| OK[Review로 자동 진행]
```

| 경로 | 흐름 |
|------|------|
| **A · 1차 보류** | 점검 → (보류) 수정 → 재점검 → 통과 → **최종 재점검** → 통과 |
| **B · 1차 통과** | 점검 → **최종 재점검** → 통과 |

- **1차 점검:** always first `senior-security` scan. `senior-qa`와 **병렬**로 띄운다. QA fix-forward로 코드가 바뀌면 재점검·최종 재점검은 **바뀐 diff**를 본다.
- **재점검:** `senior-dev`가 보류 findings 수정 **후**. same scope. **`통과`까지** 반복. 수정 루프 **최대 2회** 후에도 보류면 사람 선택.
- **최종 재점검:** **항상 마지막**. 1차 통과 또는 재점검 통과 **이후**. same scope를 **처음부터 다시** 스캔한다. 1차 findings 표를 복사하거나 한 줄 확인으로 끝내지 않는다. Quality bar는 1차와 같다. **`통과` 전** `approve-verify` / Human Verify **금지**.

**Verify (출력 순서 기준):** QA ∥ 보안 1차(병렬) → 보안 라운드 이어서(A 또는 B) → **최종 재점검 통과** → 선택 UI 없이 `advance review`. Medium은 QA ∥ 보안 **1회** → 직접 확인 가이드 → 선택 UI (Review 없음).  
**Review (마지막 Phase):** QA → 설계 → **동일 1차→최종 재점검** (branch scope) → 사람 확인.

**보안 수정:** `senior-dev` — findings Location + Recommendation만. Verify 안에서 수정·재점검.

#### 사용자 알림 (필수 · 침묵 점검 금지)

매 라운드 **직전** 같은 채팅에 넣는다.

```
## 보안 점검 시작
- 담당: 시니어 보안 (`senior-security`)
- Phase: N · Verify | Review (마지막)
- 차수: 1차 | 재점검 | 최종 재점검
- 범위: Phase diff | branch 전체
- 상태: 점검 중입니다.
```

```
## 보안 수정 시작
- 담당: 시니어 개발 (`senior-dev`)
- 근거: 시니어 보안 findings (Critical/High)
- 상태: 보안 취약점 수정 중입니다.
```

- Isolation Pass: `▶ 전문 에이전트 시작: 시니어 보안 · <차수> · <범위>` / `▶ … 시니어 개발 · 보안 수정`
- **생략:** `## 보안 점검 생략` + 이유
- 라운드 끝: **`## 보안 점검 완료`** + **차수** + findings + verdict

1차→최종 재점검은 **Large만**. Small/Medium 보안 횟수는 § Task size 표.

### Specialist gate map (enabled · Delivery Phase)

| Step | Launch | 승인 → gate (순서) | advance |
|------|--------|---------------------------|---------|
| 1 Explore | `senior-architect` → `senior-pm` | 자동 (`설계 충분`일 때) | `document` |
| 2 Document | `senior-architect` or `senior-pm` | 자동 | `plan` |
| 3 Plan | `senior-pm` → (UI) `senior-design` | **사람** `approve-plan-body` → (UI) `approve-design-spec` | `implement` |
| 4 Implement | `senior-dev` | 자동 | `verify` |
| 5 Verify | `senior-qa` ∥ (code Phase) `senior-security` 1차 병렬 | 자동 (보안 라운드 통과 뒤) | `review` |
| 6 Review | `senior-qa` → `senior-architect` → (last Phase) `senior-security` | **사람** 확인 메뉴 → `approve-verify` → `allow-commit` | 사람 커밋 뒤 `next-phase` / done |

**통과(사람 확인, step `review`):** `approve-verify` → `allow-commit` (순서) → 멈추고 사람이 커밋 → “다음” → `next-phase`. `verify_approved` 없으면 커밋 훅 차단.

**Review에서 고칠 것이 나오면:** Review 중에는 코드를 쓸 수 없다. 승인된 Plan 범위 안의 문제면 묻지 않고 `advance implement` → `senior-dev` 수정 → `advance verify`(관련 테스트와 보안 재점검 → 최종 재점검) → `advance review`. **최대 2회**, 그래도 남으면 사람에게 묻는다. 범위를 바꿔야 하면 바로 묻는다. 고치지 않고 넘기는 사소한 지적은 사람 확인 메뉴 앞에 적는다.

**next-phase / approve-plan:** Phase delivery flags 전부 리셋. Both write **`.cursor/handoff.md`**. 사람이 커밋하고 “다음”이라고 하면 `next-phase` 뒤 **이 채팅에서 Explore→Document→Plan까지 바로 이어간다**. 토큰 절약용 새 Chat 안내(`.cursor/handoff.md`)는 한 줄로만 알리고 답을 기다리지 않는다. 사람이 새 Chat을 원하면 **## 새 Chat handoff**(Start prompt + host line)를 보여 주고 멈춘다.

### 마무리 기록 (모든 크기)

대화는 사라지고 파일만 남는다. 결과를 보고하기 **전에** 아래를 맞춰 같은 커밋에 들어가게 한다. 이것 때문에 따로 멈춰 묻지 않는다.

- **명령:** 실행·테스트 방법이 생기거나 바뀌었으면 `AGENTS.md` § 프로젝트 정보를 고친다. 이번에 실제로 돌려 본 명령만 적는다. 승인은 필요 없다.
- **배운 점:** 다음 작업에서도 쓸 내용(되풀이된 실수, 코드만 봐서는 모르는 규칙, 사람이 고쳐 준 방식)이 있을 때만, **최대 2줄**을 `프로젝트 정보에 적어 두면 좋을 점 (원하면 “적어줘”라고 말해 주세요)`로 제안한다. 확인 메뉴가 있으면 직접 확인 가이드보다 **앞**에 둔다. 메뉴 번호로만 답한 것은 동의가 아니다. “적어줘”라고 하면 `allow-commit` 전에 적고, 이미 커밋한 뒤라면 다음 작업의 커밋에 넣는다(그 사이 `next-phase`를 막지 않게 `next-phase` 뒤에 적는다). 사람이 직접 “이건 우리 규칙이야”라고 말한 것은 묻지 않고 적고 알린다. 없으면 아무 말도 하지 않는다. 코드에 보이는 것, 이번에만 쓰는 것, secret·개인정보는 제안하지 않는다. 배운 점이 10줄을 넘으면 합치거나 지울 것을 함께 제안한다.
- **넘길 내용 (Phase가 있는 작업):** 사람 확인 메뉴를 내기 전에 Phase Plan § 다음으로 넘길 내용(정한 것 / 남은 문제 / 다음 할 일)을 이번 Phase 기준으로 새로 쓴다 (오케스트레이터가 쓴다. 첫 줄에 `Phase N 기준`). 각 1–3줄. `next-phase`가 이것을 handoff에 옮기고 새 세션이 읽는다. K4에서 처음 계획을 쓸 때도 채운다.

### Explicit role override

If the user names a senior role this turn (e.g. `시니어 QA로만`, `시니어 디자인 관점으로`), **launch only that agent**. Skip other specialists unless they asked for a sequence (e.g. 설계 후 QA). Still honor Phase step limits (no Implement during Explore) and phase-gate rules. See `guide.md` §2-3.

### Stack 결정 (설계와 함께 · 필수)

프론트엔드·백엔드·DB는 **계획보다 먼저** 정한다. 파일 목록·테스트·일정이 Stack에 따라 달라지기 때문이다. AI가 침묵하고 Next.js 등을 고르면 실패.

| 상황 | 언제 정하나 | 어떻게 |
|------|-------------|--------|
| 새 제품 Large | **K2 설계 승인** | 설계에 추천 조합과 대안 조합을 넣고 K2 메뉴에서 함께 고른다 (`project-kickoff` § K2) |
| 간이 킥오프 | **설계+Plan 승인** | 계획의 `제안 Stack`에 추천과 이유, 대안 한 줄. 계획을 승인하면 확정 |
| Medium · 기존 앱 Large | 계획 승인 | 지금 코드의 Stack을 그대로 쓴다. 없던 레이어만 계획에서 추천과 대안을 낸다 |

- **이미 앱 코드가 있다:** 문서가 미정이어도 실제 코드(파일·manifest)에서 읽은 스택을 쓴다. 다른 언어로 바꾸는 선택지를 내지 않고, 계획의 “정할 점”에도 넣지 않는다. 이번 작업에 **아직 없는 레이어**(예: 처음 붙이는 DB)가 필요할 때만 그 레이어를 계획에서 정한다.
- **사람이 언어를 말했다:** 그 값을 쓰고 대안을 내지 않는다. 제품에 맞지 않으면 이유를 한 줄로 알린다.
- **사람이 맡겼다:** “네 제안대로”, “알아서 정해줘”면 추천 조합으로 정하고 다시 묻지 않는다. K2 설계나 계획의 승인은 그대로 받는다.

**조합 만들기:** 레이어를 따로 고르지 않고 **함께 쓸 수 있는 한 세트**(프론트엔드 + 백엔드 + DB + 배포)로 낸다. K1 답·설계·Constraints(플랫폼·배포·팀 경험·외부 연동)를 근거로 **이 프로젝트에 맞게** 만든다. 매번 React/Next.js/PostgreSQL을 내지 않는다. 필요 없는 레이어는 **없음**. 조합마다 고른 이유, 단점, 비용이나 배포에서 달라지는 점을 개발자가 아니어도 알 수 있게 한 줄씩 적는다.

**기록:** 승인된 값은 `docs/architecture.md`의 Stack 세 줄에 적는다 (새 제품 Large는 K3, 그 외는 `senior-dev`를 띄우기 **전에** 오케스트레이터가). 답변에 `Stack: … — <근거>` 한 줄로 알린다. 미정으로 남기면 실패.

**아직 미정이면** (예전 흐름으로 만든 계획 등): 앱 코드를 쓰기 전에 멈춘다. 추천 조합과 대안 조합을 한 질문으로 묻고, 답을 기록한 다음 구현한다. 고른 조합 때문에 승인된 계획의 파일·테스트가 달라지면 계획을 고쳐 다시 승인받는다.

### Quality

The primary `senior-*` skill’s **Quality bar** is mandatory. Generic adjectives, empty Out, “구현 완료” with no paths, or a 직접 확인 가이드 a stranger cannot follow all fail—**rewrite before** the human choice UI. Do not skip Self-check.

**그림 누락 금지:** Explore / Document / Plan (and kickoff K1 이해·K2/K3/K4) replies that ask the human to look at a 한눈 그림 must include, in **this same message**, a mermaid code fence **and** a one-line `글 흐름: A → B → C`. Asking “바로 위 그림을 보세요” with no diagram in the reply is a fail—draw it, then AskQuestion.

### Step order (required)

1. **Explore** — Launch **`senior-architect`**: no code. Requirements, related code, patterns, blast radius, **한눈 그림** (Mermaid + `글 흐름`).  
   Then launch **`senior-pm`**: **설계 검수** (§ Explore design review). Compare architect output to Phase Goal/In/Out and product/architecture docs.  
   - **`설계 충분`:** show updated **한눈 그림** (if architect revised earlier), then `advance document` without asking.  
   - **`보완 필요`:** show **`## 설계 검수 완료`** + gaps + **one 보완 질문**; after human answer → **`senior-architect` delta** → **PM 재검수** (max 2 loops).  
2. **Document** — Update relevant `docs/` / README from evidence only. Foundation product/architecture docs are kickoff **K3**. Phase 1+ Document is **deltas only**.  
   Show the Explore mermaid again (or the updated one if the flow changed) in chat; put it in the docs you touch if the journey/system changed. Then `advance plan` without asking.
3. **Plan** — Launch **`senior-pm`** first. This is the first stop of the Phase: summarize Explore and the changed docs in 2–4 lines so the human reviews them together with the Plan.  
   **If UI Phase:** `./scripts/gate.sh phase-ui true`, then launch **`senior-design`** for visual spec (required). Attach spec path in Plan (`## Design spec`).  
   **If no UI:** `./scripts/gate.sh phase-ui false`.  
   Detail this Phase (files, order, tests, User Test Guide draft). Wait for human approval before Implement.  
   **Do not** offer implement approval until `senior-design` output exists when UI Phase.  
   Before the approve/implement choice, show:
   - **한눈 그림**: Mermaid of **this Phase only** (작업 순서: 무엇 → 무엇). Not the whole 1→N kickoff diagram unless reminding context in one line.
   - **지금 볼 곳**: every path this Phase will change, plus how to open in the editor (Cursor: `Cmd+P`).
   AskQuestion prompt: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 <Plan 경로> 를 연 뒤 어떻게 할까요?`

   예시:
   ```mermaid
   flowchart LR
     A["1 스키마"] --> B["2 API"]
     B --> C["3 UI"]
     C --> D["4 테스트"]
   ```
   ```
   ## 지금 볼 곳
   - 그림: 선택 버튼 **바로 위**, 이 답변 안의 Mermaid
   - 파일: 에디터에서 경로로 열기 (Cursor는 `Cmd+P`)
     - `.cursor/plans/<name>.md` — 이 Phase 상세
   ```
4. **Implement** — Launch **`senior-dev`** only. If UI Phase, dev must follow **`senior-design`** spec path from Plan.  
   Stack must already be decided (K2 or this Plan). If a line is still 미정, stop before app code and follow § Stack 결정 “아직 미정이면”. Minimal changes in the **chosen** Frontend / Backend / Database only. Do not switch stack.  
   If the product is now runnable, put **실행 가이드** in the chat (준비 / 실행 / 접속) and fill `README.md` Setup + `docs/development.md` from evidence (no guessed commands). If there is nothing to run, say so in one line. Then `advance verify` without asking.
5. **Verify** — Launch **`senior-qa`** ∥ (code Phase) **`senior-security` 1차** in **parallel**. Then (Large) **1차→최종 재점검** (§ Security review; Small/Medium은 § Task size 횟수): 1차 → (통과→최종 | 보류→`senior-dev`→재점검→최종). **최종 재점검 통과** 필수.
   `senior-qa` drafts the **직접 확인 가이드** here. (Large) After the last required security round passes, `advance review` without asking: **no decision UI at Verify**.
   Small/Medium have no Review: after the required checks (§ Task size) show 직접 확인 가이드 → decision UI here.
6. **Review** — Launch **`senior-qa`** then **`senior-architect`**. Read-only: requirements missed, bugs, unnecessary changes. Problems → **Review에서 고칠 것이 나오면** (§ Specialist gate map).
   **Last Phase:** **1차→최종 재점검** (branch scope, same A/B paths) → **최종 재점검 통과**.
   Then the one human check of the Phase. Order in the reply: Verify·Review 결과 요약(고친 것, 남긴 지적) → 보안 결과 → (last Phase) **실행 가이드** → **역할 기여** → **직접 확인 가이드** → decision UI. Never `approve-verify` before the human answered.
   Fill this Phase’s **역할 기여** bullets in the Plan. On the last Phase, compile the whole-project table in chat and in the Plan.

   실행 가이드 = how to start the finished product.
   역할 기여 = which 시니어 역할 made what, and how it is used (evidence from Plan/docs/code; unused roles = “해당 없음”).
   직접 확인 가이드 = how to check this Phase.

   ```
   ## 실행 가이드
   - 준비: (런타임·설치 명령. `.env.example` 이름만, 실제 secret 금지)
   - 실행: (복사해 실행할 명령)
   - 접속: (URL / 열 화면)
   - 상세: `README.md`, `docs/development.md`
   ```

   ```
   ## 역할 기여
   | 역할 | 만든 것 | 어떻게 쓰이는지 |
   | 시니어 기획 | (경로·산출물) | (범위·우선순위 기준으로 어디에 쓰였는지) |
   | 시니어 설계 | | |
   | 시니어 디자인 | 해당 없음 (UI 없음) | |
   | 시니어 개발 | | |
   | 시니어 QA | | |
   | 시니어 보안 | | |
   ```
   Same table goes into the Phase Plan `## 역할 기여 (전체)`. Kickoff K1–K4도 한 줄씩 넣는다.

   ```
   ## 직접 확인 가이드
   - 실행: (복사해 실행할 명령, 또는 열 화면/URL)
   - 확인: (클릭·입력·볼 화면을 순서대로)
   - 기대: (성공이면 어떻게 보여야 하는지)
   - 실패 시: (에러 문구, 재현 순서, 기대 vs 실제를 채팅에 붙여 주세요)
   ```

   If there is no runnable UI (protocol/docs-only Phase), say so and give file/CLI checks instead of “플레이”.  
   AskQuestion prompt (Large, `<번호>` = `gate.json`의 `phase` 숫자): `Phase <번호>을 직접 플레이해 보신 결과는 어떤가요?`  
   Docs-only: `Phase <번호>을 직접 확인해 보신 결과는 어떤가요?`  
   Small/Medium에는 Phase가 없다: `직접 써 보신 결과는 어떤가요?` (“Phase”를 쓰지 않는다)  
   Option labels must not mention 커밋. After 통과: `approve-verify` → `allow-commit`, then **stop** with one line: `커밋한 뒤 “다음”이라고 하시면 Phase <번호+1> 상세 계획까지 진행합니다.` (last Phase: `커밋한 뒤 “끝”이라고 하시면 게이트를 끄고 마칩니다.` → “끝”이면 `./scripts/gate.sh off` (켜 두면 다음 작은 수정이 막힌다).) Humans `git commit` themselves. If `git status` shows nothing to commit, do not stop.
   On “다음”: `next-phase`. If it stops on uncommitted changes, show the list and ask whether to commit first or go on (`--allow-dirty`).

### After each step

Every reply for this Phase work must include the line `역할: 시니어 ○○` (launched specialist, or orchestrator naming whom it launched).  
Report: what changed. At a **사람 승인 지점**, add a **decision UI**; at an automatic step, continue to the next step in the same turn. Prefer **`AskQuestion`** (or host equivalent) with Korean options from `guide.md` §4; if unavailable, use numbered Korean text. When the choice is “approve this design/docs/plan”, show a small **Mermaid 한눈 그림**, then **지금 볼 곳** (채팅 안 그림 + 에디터에서 열 실제 경로). After Explore/Document, show the step’s **한눈 그림**. After Implement, show **실행 가이드** if runnable. After Review (Small/Medium: after Verify), show **직접 확인 가이드** first (and **실행 가이드** then **역할 기여** first if this is the last Phase). Do not pass a 사람 승인 지점 without an explicit choice this turn.

### Gate (when the phase gate is enabled)

- Source of truth is the `.git/phase-gate.json` mirror (`gate.json` is the view), not plan Status markdown.
- Never edit `gate.json` or the mirror directly.
- **사람 승인 지점:** after an explicit human chat choice, run the matching `./scripts/gate.sh` command; otherwise re-offer the menu (terminal CLI is equivalent). **자동 구간:** run `advance document` / `advance plan` / `advance verify` / `advance review` / `phase-ui` yourself when the step is done.
- **Per-step flags:** `explore_approved`, `document_approved` (완료 기록. `advance`가 자동으로 켠다), `plan_body_approved`, `design_spec_approved` (if UI), `verify_approved`. See **Specialist gate map** above.
- Code writes require `plan_approved`, step `implement` or `verify`, and for **implement**: `plan_body_approved` + (`design_spec_approved` if `phase_has_ui`). From `advance review` on, code writes are **blocked** (review·human_verify). To fix code: `advance implement` (resets `verify_approved`·`allow_commit`) → Verify → Review again.
- `approve-verify` works only at step `review` (or `human_verify`), after the human checked. `next-phase` stops when there are uncommitted changes; use `--allow-dirty` only when the human chose to go on without committing.
- `allow-commit` requires `verify_approved` when enabled. While commit is not allowed, commit-creating git commands (`merge`·`pull`·`cherry-pick`·`revert`·`rebase`·`am` …) are blocked too (`.githooks/pre-merge-commit`).
