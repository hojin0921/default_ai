# Delivery Phase — Large

`SKILL.md`에서 크기가 **Large**로 정해졌을 때만 읽는다. § Task size · Specialist launch · Stack 결정 · 결과 확인 · 보안 점검 알림 · 계획 문서 · Quality · 마무리 기록은 `SKILL.md`에 있다.

Work **only the current Phase** and **only the current step**. Do not start the next Phase until **Human Verify** (사람 확인: one check per Phase, after Review).

### 사람 승인 지점 (원문은 여기)

사람 승인은 **되돌리기 어렵거나 사람만 판단할 수 있는 곳**에만 둔다. 나머지는 묻지 않고 **같은 턴에서 바로 다음 단계로** 간다. 다른 문서는 이 표를 요약만 한다.

| 지점 | 승인 | 이유 / 다음 |
|------|------|-------------|
| K1 이해 요약 → 크기 확정·gate `on` → K2 | 자동 | 바로 이어지는 K2 설계에서 확인한다 |
| **K2 전체 설계** (Stack 포함) | **필수** `approve-design` | 무엇을 무엇으로 만들지 정한다 |
| K3 docs → K4 | 자동 (`kickoff phase_plan`) | 합의한 설계를 옮겨 적는 일이다 |
| **K4 전체 계획 + Phase 1 상세 Plan** (UI면 디자인 스펙 포함) | **필수** (1회로) `approve-plan` … `advance implement` | 전체 계획만 따로 물으면 새로 정할 것이 거의 없다. 순서: `project-kickoff` § K4 |
| Phase 2부터 Explore → Document → Plan | 자동 (`advance document` → `advance plan`) | 코드를 바꾸지 않는다. Plan 승인 때 함께 본다 |
| **기존 앱 Large의 설계+계획** | **필수** (1회로 K2·K4·Phase 1 상세 Plan을 함께) | § 기존 앱 Large |
| **Phase 2부터 상세 Plan** (UI면 디자인 스펙 포함) | **필수** `approve-plan-body` … | 코드를 쓰기 직전이다 |
| Implement → Verify → Review | 자동 (`advance verify` → `advance review`) | 사람이 보기 전에 AI가 찾을 수 있는 문제를 먼저 찾아 고친다 |
| **사람 확인** (Review 뒤 1회) | **필수** `approve-verify` → `allow-commit` | 써 본 결과는 사람만 안다. Phase 마무리도 겸한다 |
| 사람이 커밋 → 다음 Phase | 사람이 “다음”이라고 하면 `next-phase` | `next-phase`가 커밋을 다시 잠그므로 그 전에 사람이 커밋한다. 커밋할 변경이 없으면 멈추지 않는다 |

**자동 구간에서도 멈추고 묻는 경우:** PM 설계 검수 **보완 필요** 질문 · 승인된 설계·계획에 없는 Stack 결정이 필요할 때 · 크기 올림 · 합의한 설계나 Phase Plan의 범위를 바꿔야 할 때 · 보안 수정 2회 후에도 보류 · Review에서 나온 문제를 2회 고쳐도 남을 때 · 테스트 실패를 해결하지 못할 때 · 삭제·migration·새 dependency 등 파괴적이거나 승인된 Plan에 없는 작업.

자동 구간의 규칙: 단계 자체는 건너뛰지 않는다(산출물·전문 에이전트·Quality bar 그대로). 단계가 끝날 때마다 `✔ 조사 완료 → 문서 정리 진행`처럼 한 줄로 알리고 선택 UI는 내지 않는다. 사람이 도중에 멈춤·수정을 말하면 그것을 따른다.

### 기존 앱 Large (킥오프 없음)

앱 코드가 이미 있고 DB 스키마·로그인·아키텍처를 바꾸거나 여러 Phase가 필요한 작업. `project-kickoff`를 열지 않는다 (K1 질문·K2·K3·K4 없음). 단계·에이전트·보안은 Large 그대로이고, 앞부분의 승인만 하나로 합친다.

1. `크기: Large — 기존 앱의 <무엇> 변경`을 알리고 (질문이나 승인을 기다리며 턴을 끝내는 메시지의 첫 줄에도 적는다) `./scripts/gate.sh status`를 본다. 꺼져 있으면 `./scripts/gate.sh on` (Phase 1부터. 승인이 아니라 잠금이라 묻지 않는다). 이미 켜져 있고 다른 작업이 진행 중이면 `on` 하지 말고 이어갈지 새로 시작할지 묻는다.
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

### 새 제품의 Phase 1

조사할 코드가 아직 없으므로 K2 설계와 검수가 Explore, K3 docs가 Document, K4에서 쓴 상세가 Plan이다. 같은 에이전트를 다시 띄워 되풀이하지 않는다. K4 승인 뒤 바로 Implement부터 한다. Phase 2부터는 6단계를 모두 거친다.

### Role map (launch this agent)

| Step | Launch (sequential if several) | Skill Quality bar |
|------|--------------------------------|-------------------|
| 1 Explore | `senior-architect` then `senior-pm` | both |
| 2 Document | `senior-architect` or `senior-pm` (doc type) | matching skill |
| 3 Plan | `senior-pm` then, if UI, `senior-design` | `senior-pm`, `senior-design` |
| 4 Implement | `senior-dev` | `senior-dev` (사람 고른 Stack + design spec if UI) |
| 5 Verify | `senior-qa` ∥ (code Phase) `senior-security` 1차 **병렬** | `senior-qa`, `senior-security` |
| 6 Review | `senior-qa` then `senior-architect` then (last Phase) `senior-security` | all |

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
| **보안 점검·재점검** | **`senior-security`** (코드 Phase **필수**) | **금지** |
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
- **보완 필요**면 gaps를 표로 남기고 **질문 하나**만 (목록 덤프 금지).
- 보완 루프 **최대 2회**. 이후에도 보완 필요면 사람이 수정 / 이대로 진행 / 보류를 고른다.
- **알림:** PM 검수 전 `## 설계 검수 시작` · 후 `## 설계 검수 완료` (verdict). 보완 질문 전 `## 설계 보완 질문`.

### Security review (required · `senior-security`)

코드·설정이 바뀐 Phase마다 **시니어 보안**이 점검한다. 오케스트레이터가 대신 쓰면 **실패**. 알림 양식은 `SKILL.md` § 보안 점검 알림.

| 시점 | 범위 | 횟수 |
|------|------|------|
| **5 Verify** (매 코드 Phase, `senior-qa`와 병렬) | Phase diff | **1차**. 민감 변경이면 통과 뒤 **최종 재점검** 1회 더 |
| **6 Review** (마지막 Phase, 사람 확인 전) | branch 전체 | **1차**. 프로젝트에 민감 변경이 있었으면 통과 뒤 **최종 재점검** 1회 더 |

- **민감 변경 (정의는 여기 하나):** 로그인·인증·권한·세션·토큰, 결제, 개인정보, secret·암호화, 파일 업로드, 셸·명령 실행, 이런 데이터의 DB 스키마, 외부 입력을 SQL·HTML·파일 경로·역직렬화로 넘기는 코드, 외부 요청·webhook, 보안·배포·CI 설정. **애매하면 민감 변경으로 본다.** 1차를 시작할 때 `민감 변경: 예/아니오 — 이유`를 적는다.
- **`senior-security`가 민감 변경이라고 하면 그 판정을 따른다.** 최종 재점검을 추가하고, 오케스트레이터가 낮추지 않는다.
- **보류 (Critical/High):** `senior-dev`가 지적한 곳만 고친다 → **재점검**. 재점검은 바뀐 줄만이 아니라 **같은 범위를 처음부터 다시** 본다. `통과`까지 반복하고, 2회 고쳐도 보류면 사람이 고른다.
- **통과한 뒤 코드가 바뀌면 그 통과는 무효다.** QA·Review 지적 수정, 사람이 직접 고친 것도 포함한다. 앱 코드·설정·dependency가 한 줄이라도 바뀌었으면 재점검한다. 바뀌었는지는 점검 결과의 Scope note에 적힌 **내용 해시**를 같은 명령으로 다시 구해 비교한다 (명령: `senior-security` § Scan rounds). 파일 목록만 비교하면 같은 파일을 다시 고친 것을 놓친다. 해시가 없거나 다르면 바뀐 것으로 본다.
- **최종 재점검:** 민감 변경에서 항상 마지막에 한다. 앞의 결과를 복사하거나 한 줄 확인으로 끝내지 않는다.

**생략할 수 있는 것은 아래뿐이다.** 생략할 때마다 `## 보안 점검 생략`과 이유(코드가 그대로임을 무엇으로 확인했는지 포함)를 적는다.

| 생략 | 조건 (모두 만족) |
|------|------------------|
| 최종 재점검 | 민감 변경이 아니다 · 마지막 점검이 `통과` · 그 뒤 코드가 그대로다 |
| 마지막 Phase의 branch 점검 | 이 작업의 Phase가 하나뿐이고 branch에 다른 변경이 없다 · Verify의 점검이 모두 `통과` · 그 뒤 코드가 그대로다 |
| Phase 점검 전체 | 문서만 바뀌었다 (코드·설정 변경 없음) |

**필요한 점검이 모두 `통과`하기 전에는** `advance review`·`approve-verify`·사람 확인으로 가지 않는다. 마지막 Phase의 branch 점검은 Review 안에서, 사람 확인 전에 한다.

### Specialist gate map (enabled · Delivery Phase)

| Step | Launch | 승인 → gate (순서) | advance |
|------|--------|---------------------------|---------|
| 1 Explore | `senior-architect` → `senior-pm` | 자동 (`설계 충분`일 때) | `document` |
| 2 Document | `senior-architect` or `senior-pm` | 자동 | `plan` |
| 3 Plan | `senior-pm` → (UI) `senior-design` | **사람** `approve-plan-body` → (UI) `approve-design-spec` | `implement` |
| 4 Implement | `senior-dev` | 자동 | `verify` |
| 5 Verify | `senior-qa` ∥ (code Phase) `senior-security` 1차 병렬 | 자동 (필요한 보안 점검 통과 뒤) | `review` |
| 6 Review | `senior-qa` → `senior-architect` → (last Phase) `senior-security` | **사람** 확인 메뉴 → `approve-verify` → `allow-commit` | 사람 커밋 뒤 `next-phase` / done |

**통과(사람 확인, step `review`):** `approve-verify` → `allow-commit` (순서) → 멈추고 사람이 커밋 → “다음” → `next-phase`. `verify_approved` 없으면 커밋 훅 차단.

**Review에서 고칠 것이 나오면:** Review 중에는 코드를 쓸 수 없다. 승인된 Plan 범위 안의 문제면 묻지 않고 `advance implement` → `senior-dev` 수정 → `advance verify`(관련 테스트와 보안 재점검. 민감 변경이면 최종 재점검까지) → `advance review`. **최대 2회**, 그래도 남으면 사람에게 묻는다. 범위를 바꿔야 하면 바로 묻는다. 고치지 않고 넘기는 사소한 지적은 사람 확인 메뉴 앞에 적는다.

**next-phase / approve-plan:** Phase delivery flags 전부 리셋. Both write **`.cursor/handoff.md`**. 사람이 커밋하고 “다음”이라고 하면 `next-phase` 뒤 **이 채팅에서 Explore→Document→Plan까지 바로 이어간다**. 토큰 절약용 새 Chat 안내(`.cursor/handoff.md`)는 한 줄로만 알리고 답을 기다리지 않는다. 사람이 새 Chat을 원하면 **## 새 Chat handoff**(Start prompt + host line)를 보여 주고 멈춘다.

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
5. **Verify** — Launch **`senior-qa`** ∥ (code Phase) **`senior-security` 1차** in **parallel**, then the further rounds § Security review asks for.
   `senior-qa` drafts the **직접 확인 가이드** here. After the required security rounds passed, `advance review` without asking: **no decision UI at Verify**.
6. **Review** — Launch **`senior-qa`** then **`senior-architect`**. Read-only: requirements missed, bugs, unnecessary changes. Problems → **Review에서 고칠 것이 나오면** (§ Specialist gate map).
   **Last Phase:** `senior-security` with branch scope (§ Security review: rounds, and when it may be skipped).
   Then the one human check of the Phase. Order in the reply: Verify·Review 결과 요약(고친 것, 남긴 지적) → 보안 결과 → (last Phase) **실행 가이드** → **역할 기여** → **직접 확인 가이드** → decision UI. Never `approve-verify` before the human answered.
   Fill this Phase’s **역할 기여** bullets in the Plan. On the last Phase, compile the whole-project table in chat and in the Plan.

   실행 가이드·직접 확인 가이드 forms: `SKILL.md` § 결과 확인.
   역할 기여 = which 시니어 역할 made what, and how it is used (evidence from Plan/docs/code; unused roles = “해당 없음”).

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

   AskQuestion prompt (Large, `<번호>` = `gate.json`의 `phase` 숫자): `Phase <번호>을 직접 플레이해 보신 결과는 어떤가요?`  
   Docs-only: `Phase <번호>을 직접 확인해 보신 결과는 어떤가요?`  
   Option labels must not mention 커밋. After 통과: `approve-verify` → `allow-commit`, then **stop** with one line: `커밋한 뒤 “다음”이라고 하시면 Phase <번호+1> 상세 계획까지 진행합니다.` (last Phase: `커밋한 뒤 “끝”이라고 하시면 게이트를 끄고 마칩니다.` → “끝”이면 `./scripts/gate.sh off` (켜 두면 다음 작은 수정이 막힌다).) Humans `git commit` themselves. If `git status` shows nothing to commit, do not stop.
   On “다음”: `next-phase`. If it stops on uncommitted changes, show the list and ask whether to commit first or go on (`--allow-dirty`).

### After each step

Every reply for this Phase work must include the line `역할: 시니어 ○○` (launched specialist, or orchestrator naming whom it launched).  
Report: what changed, 갱신한 docs, 남은 이슈, 다음에 할 일. At a **사람 승인 지점**, add a **decision UI**; at an automatic step, continue to the next step in the same turn. Prefer **`AskQuestion`** (or host equivalent) with Korean options from `guide.md` §4; if unavailable, use numbered Korean text. When the choice is “approve this design/docs/plan”, show a small **Mermaid 한눈 그림**, then **지금 볼 곳** (채팅 안 그림 + 에디터에서 열 실제 경로). After Explore/Document, show the step’s **한눈 그림**. After Implement, show **실행 가이드** if runnable. After Review, show **직접 확인 가이드** first (and **실행 가이드** then **역할 기여** first if this is the last Phase). Do not pass a 사람 승인 지점 without an explicit choice this turn.

### Gate (when the phase gate is enabled)

- Source of truth is the `.git/phase-gate.json` mirror (`gate.json` is the view), not plan Status markdown.
- Never edit `gate.json` or the mirror directly.
- **사람 승인 지점:** after an explicit human chat choice, run the matching `./scripts/gate.sh` command; otherwise re-offer the menu (terminal CLI is equivalent). **자동 구간:** run `advance document` / `advance plan` / `advance verify` / `advance review` / `phase-ui` yourself when the step is done.
- **Per-step flags:** `explore_approved`, `document_approved` (완료 기록. `advance`가 자동으로 켠다), `plan_body_approved`, `design_spec_approved` (if UI), `verify_approved`. See **Specialist gate map** above.
- Code writes require `plan_approved`, step `implement` or `verify`, and for **implement**: `plan_body_approved` + (`design_spec_approved` if `phase_has_ui`). From `advance review` on, code writes are **blocked** (review·human_verify). To fix code: `advance implement` (resets `verify_approved`·`allow_commit`) → Verify → Review again.
- `approve-verify` works only at step `review` (or `human_verify`), after the human checked. `next-phase` stops when there are uncommitted changes; use `--allow-dirty` only when the human chose to go on without committing.
- `allow-commit` requires `verify_approved` when enabled. While commit is not allowed, commit-creating git commands (`merge`·`pull`·`cherry-pick`·`revert`·`rebase`·`am` …) are blocked too (`.githooks/pre-merge-commit`).
