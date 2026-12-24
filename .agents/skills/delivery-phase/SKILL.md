---
name: delivery-phase
description: >-
  Runs one Delivery Phase sized by task: Small (Implement→Verify), Medium
  (short Explore/Plan→Implement→Verify), Large (fixed 6 steps Explore→Document→
  Plan→Implement→Verify→Review) with User Test Guide. Use when the user approves
  a plan, asks to start or continue a Phase or task, advance a step, or says
  explore / document / plan / implement / verify / review.
---

# Delivery Phase

## Instructions

**크기를 먼저 정한다** (§ Task size). 이 파일은 모든 크기의 공통 규칙과 Small·Medium 절차다.

- **Small · Medium:** 이 파일만 읽는다. `large.md`는 열지 않는다.
- **Large:** 이 파일과 **같은 폴더의 `large.md`를 모두 읽은 뒤** 시작한다. 다른 문서가 가리키는 `delivery-phase` § 기존 앱 Large · 사람 승인 지점 · Role map · Explore design review · Security review · Specialist gate map · Step order · Gate는 `large.md`에 있다.

At the start of each reply for this work, state the active role line, e.g.
`역할: 시니어 설계` (orchestrator: which specialist you launched).

You are the **orchestrator**. Do **not** write specialist artifacts yourself (Small 예외: 아래 Task size).

### Task size (먼저 판정 · 원문은 여기)

파일을 바꾸는 작업이면 첫 응답에 `크기: Small | Medium | Large — <이유 한 줄>`을 쓴다. 질문·검토·조사처럼 파일을 바꾸지 않는 요청에는 쓰지 않는다. 사람이 바꾸면 그 크기를 따른다. **기본은 Small/Medium.** **없던 기능(명령·버튼·화면·API·옵션·파일 형식)을 추가하면 파일 하나여도 Medium**. **앱 코드가 아직 없는 저장소**에서 앱·웹페이지·도구를 만들어 달라는 요청은 작아도 **새 제품**이다: 이 Skill로 계획을 쓰지 말고 `project-kickoff`를 열어 K1부터 하고, K1 끝에 **간이 킥오프**(Medium, 아래)인지 Large인지 정한다. **이미 있는 앱**의 스키마·로그인·아키텍처 변경이나 여러 Phase 작업은 킥오프 없이 **기존 앱 Large**(`large.md`)로 한다. **애매하면 한 단계 위.** 속도를 위해 크기를 낮추지 않는다. 아래 표가 크기별 단계·에이전트·보안·승인의 **유일한 기준**이다. 다른 문서(AGENTS.md, CLAUDE.md, guide.md 등)는 이 표를 요약만 한다.

| | **Small** | **Medium** | **Large** (새 제품 킥오프 · 기존 앱 Large) |
|---|---|---|---|
| 기준 | 이미 있는 동작을 바로잡기: 버그·문구·설정값·문서·이름 변경. 파일 수로 정하지 않는다. 새 기능·새 dependency·스키마·auth·공개 API 변경 없음 | 새 기능 하나 (파일 수와 무관). 영향 범위가 한 모듈/화면 안. 또는 **작은 새 제품** (간이 킥오프) | 간이 킥오프 조건을 벗어난 새 제품, 여러 Phase가 필요한 기존 앱 작업, 또는 스키마·auth·아키텍처 변경 |
| 단계 | Implement → Verify | Explore(짧게) → Plan(짧게) → Implement → Verify | 6단계 전부 (`large.md` § Step order) |
| 에이전트 | spawn 없음. 오케스트레이터가 `senior-dev` → `senior-qa` Skill 기준으로 직접 수행 | `senior-architect`(Explore+짧은 Plan. 간이 킥오프는 `senior-pm`) → (UI면 `senior-design` 짧은 스펙) → `senior-dev` → `senior-qa` ∥ `senior-security` **병렬** | `large.md` § Role map 그대로 |
| PM 설계 검수 | 없음 | 없음 (사람이 Plan 확인) | 필수 |
| 보안 | auth·secret·입력 처리·파일/쉘·dependency·설정을 건드릴 때만 `senior-security` **1회** | `senior-security` **1회** | **1회**. 보류면 수정 → 재점검. **민감 변경**은 통과 뒤 최종 재점검 1회 더 (`large.md` § Security review) |
| Review 단계 | 없음 | 없음 | 있음 |
| 사람 승인 | 결과 확인 1회 | Plan 1회 + 결과 확인 1회 | `large.md` § 사람 승인 지점만 |
| gate | `off` 권장 | `off` 권장 | `on` (Agent가 켠다. 새 제품은 K1 끝, 기존 앱은 크기를 알린 직후) |

- **간이 킥오프 (작은 새 제품 = Medium):** 화면 1–2개, 최대 3단계, 서버·로그인·DB 스키마·외부 연동(결제 등) 없음을 **모두** 만족할 때. **나눠서 만든다는 이유만으로 Large로 올리지 않는다**: 첫 단계만 계획하고, 다음 단계는 하나씩 기능 추가(Medium)로 한다. K1 질문은 그대로, 설계와 Plan은 한 파일로 **승인 1회**, 결과 확인 1회. 절차: `project-kickoff` § 간이 킥오프. 하나라도 아니면 Large.
- **Medium 순서:** ① 관련 코드를 읽고 짧은 계획(바뀌는 동작·파일·정할 점·테스트, 새로 정할 언어·DB가 있으면 `제안 Stack`)을 답변에 보여 준다 → ② `1. 이대로 진행 / 2. 수정 / 3. 보류`를 묻고 **그 턴을 끝낸다** (코드 없음) → ③ 승인 후 `docs/architecture.md`의 Stack 세 줄이 **미정**이면 오케스트레이터가 승인된 계획의 값으로 먼저 채우고(§ Stack 결정) `senior-dev` 구현 → ④ `senior-qa` ∥ `senior-security` 1회 → ⑤ 직접 확인 가이드와 결과 확인 (§ 결과 확인). gate가 꺼져 있어도 같다. 사람이 "묻지 말고 바로 해"라고 하면 ②만 생략한다.
- **승격:** 작업 중 기준을 넘으면(없던 기능이나 새 dependency가 필요함, auth·스키마 변경 발견 등) 멈추고 `크기 올림: Small → Medium — <이유>`를 알린 뒤 사람이 고르게 한다. 몰래 키우거나 줄이지 않는다.
- **품질 바닥:** 크기와 무관하게 해당 `senior-*` **Quality bar**를 지킨다. Small은 spawn만 생략하고, `senior-dev` → `senior-qa` 기준으로 구현·검증한다. Medium UI는 `senior-design` 짧은 스펙 없이 시각을 만들지 않는다 (화면 1개짜리 간이 킥오프는 승인 뒤, 구현 전에 쓴다). Small이 레이아웃·색·컴포넌트를 바꾸면 Medium으로 올린다.
- **재점검 (모든 크기):** 보류면 `senior-dev`가 고친 뒤 같은 범위를 재점검한다. **통과한 뒤 앱 코드·설정·dependency가 바뀌면 그 통과는 무효다.** QA 지적을 고친 것도 포함한다. 그래서 Medium은 QA와 보안의 지적을 **함께 고친 다음** 재점검 1회로 끝낸다. 2회 고쳐도 보류면 사람이 고른다.
- **공통 유지:** Stack 결정(계획 승인과 함께, 첫 앱 코드 전), 관련 테스트 실행, 직접 확인 가이드, secret 금지는 크기와 무관하게 지킨다. 테스트 실패를 무시·삭제·우회하지 않는다.
- gate `on`이면 크기와 무관하게 게이트 훅(단계 순서, Plan·사람 확인 승인)이 적용된다. gate `on`인 Small/Medium은 Verify가 끝나면 Review 에이전트 없이 `advance review`만 실행하고 사람 확인 메뉴를 낸다 (`approve-verify`는 step `review`에서만 된다). Small/Medium을 빠르게 하려면 사람이 `gate.sh off`를 고른다. 켜는 쪽은 Large일 때 Agent가 묻지 않고 한다 (이미 켜져 진행 중이면 먼저 묻는다: `project-kickoff` § 크기 확정).
- Small/Medium의 직접 확인 가이드는 짧게(실행·확인·기대 3줄)도 된다. 관찰 가능한 기대 결과는 남긴다.

### Specialist launch (required)

1. Pick agent(s) from § Task size (Large: `large.md` § Role map) or the user override. Several → **sequential** (예외: Verify의 `senior-qa`와 `senior-security` 1차는 **병렬**).
2. Launch with the host adapter:
   - **Cursor:** custom subagent / Task `subagent_type` = agent `name` (`.cursor/agents/<name>.md`)
   - **Claude Code:** `.claude/agents/<name>.md`
   - **Codex:** spawn `.codex/agents/<name>`
   - **Antigravity:** `invoke_subagent` (`.agents/agents/<name>.md`)
3. **입력 패키지** (자식은 대화 이력이 없음): current step, In/Out, paths to related docs/plans, previous specialist artifacts, **Stack (Frontend / Backend / Database)** when implementing. No `.env` secrets.  
   For **`senior-security`**: add **scope** + **round** (`1차` | `재점검` | `최종 재점검`) + (Large) `민감 변경: 예/아니오 — 이유` + prior findings when re-scanning. Phase diff at Verify; branch at last Review. How many rounds: § Task size (Large: `large.md` § Security review).
4. If spawn API is missing: **Isolation Pass** — `▶ 전문 에이전트 시작: 시니어 ○○` then follow **only** that skill, then `▶ 전문 에이전트 종료`. Do not mix other roles in that block.
5. After specialists return: at a **사람 승인 지점**, 한눈 그림 (when required), 지금 볼 곳, AskQuestion, and run the approval `gate.sh` commands only after an explicit human choice this turn. Elsewhere: one-line progress note, run the automatic `gate.sh` command, continue.

Fail: writing plan body, visual spec, app code, or UTG as the orchestrator without launching the specialist (or Isolation Pass).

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

### 계획 문서 (길이 · 빈 곳 · 범위)

- **상한:** 간이 계획 화면 1개 120줄(본문 80 + 화면 스펙 40), 화면 2개 150줄(90 + 60) · 설계 150줄 · 전체 계획 120줄 · Phase마다 상세 120줄 · 시각 스펙 150줄. 입력 패키지에 적어 주고, 담당은 처음부터 그 안에서 쓴다. 반복·버린 안·코드로 정할 세부는 적지 않는다. 줄 수는 오케스트레이터가 승인 메뉴 전에 `wc -l`로 한 번 보고, 20% 넘게 초과했을 때만 넘친 절을 줄이게 한다. 줄 수를 맞추려고 파일을 다시 쓰지 않는다. 수용 기준·오류 처리·데이터·보안은 빼지 않는다.
- **맨 위 `## 요약`** 10줄 이내: 만드는 것, 안 만드는 것, 틀리면 곤란한 가정, 위험. 사람에게는 이것만 읽어도 된다고 알린다.
- 같은 내용은 한 파일에만 쓰고 나머지는 경로로 가리킨다. 검수 표·수정 이력은 파일에 쌓지 않는다. 본문을 고치고 답변에 한두 줄로 알린다. 담당의 보고는 경로와 사람이 정할 것만 10줄 이내. 파일 내용을 되풀이하지 않는다.
- **빈 곳을 남긴 채 승인을 묻지 않는다.** 검토에서 나온 빈 곳은 먼저 파일에 반영한다. 사람만 정할 수 있는 것은 메뉴 위에 질문으로 낸다.
- **전제와 위험은 승인 전에:** 추천 방식이 기대는 전제(예: 껐다 켜도 저장이 남는지)는 이 컴퓨터에서 짧게 볼 수 있으면 계획을 쓰는 담당이 임시 폴더에서 먼저 확인한다(`mkdir -p /tmp/<폴더>`를 **따로** 먼저 실행하고, 다음 명령부터 `cd /tmp/<폴더> && …`로 시작한다. 경로는 변수에 넣지 않고, 확인 코드는 파일로 쓰고 실행하며, 저장소 경로·`cp`·`curl`을 섞지 않는다. 그러면 게이트가 막지 않는다. 서버를 앞에서 띄워 멈춰 있지 않게 한다). 못 하면 “확인 전”이라고 적는다. 데이터를 저장하면 어떻게 사라질 수 있는지, 누가(다른 파일·프로그램·사람) 읽거나 고칠 수 있는지를 요약과 답변에 쓴다.
- **요청하지 않은 기능**은 In이 아니라 “나중에”에 둔다. 없으면 데이터를 잃는 것처럼 꼭 필요하면 이유와 함께 넣을지 묻는다.

### 결과 확인 (모든 크기)

**Small/Medium 답변 순서** (짧게): 된 것 1–3줄 → 알아야 할 것 최대 3개(계획과 다른 점, 데이터 위험) → 점검 한 줄(`테스트 8개 · QA · 보안 통과`, 사소한 지적은 개수만) → 직접 확인 가이드(실행 명령 포함. 실행 가이드는 따로 쓰지 않는다) → 메뉴.

Large는 사람에게 확인을 부탁하기 전에 아래를 이 순서로 보여 준다. 실행할 것이 없으면(문서·규칙만) 그렇다고 적고 파일·명령으로 확인하는 방법을 준다.

```
## 실행 가이드
- 준비: (런타임·설치 명령. `.env.example` 이름만, 실제 secret 금지)
- 실행: (복사해 실행할 명령)
- 접속: (URL / 열 화면)
- 상세: `README.md`, `docs/development.md`
```

```
## 직접 확인 가이드
- 실행: (복사해 실행할 명령, 또는 열 화면/URL)
- 확인: (클릭·입력·볼 화면을 순서대로)
- 기대: (성공이면 어떻게 보여야 하는지)
- 실패 시: (에러 문구, 재현 순서, 기대 vs 실제를 채팅에 붙여 주세요)
```

Small/Medium 메뉴: `직접 써 보신 결과는 어떤가요?` (화면이 없으면 `직접 확인해 보신 결과는 어떤가요?`) → `1. 통과예요 / 2. 아직 문제 있어요 / 3. 지금은 보류할게요`. Small/Medium에는 Phase가 없다 (“Phase”를 쓰지 않는다). 메뉴에 커밋을 넣지 않는다. 커밋은 사람이 한다. Large 메뉴는 `large.md` § Step order 6.

### 보안 점검 알림 (필수 · 침묵 점검 금지)

매 라운드 **직전** 같은 채팅에 넣는다.

```
## 보안 점검 시작
- 담당: 시니어 보안 (`senior-security`)
- 작업: <이번 변경> (Large: Phase N · Verify | Review)
- 차수: 1차 | 재점검 | 최종 재점검
- 범위: 이번 변경 | Phase diff | branch 전체
- 민감 변경: 예/아니오 — 이유 (Large만)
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
- 라운드 끝: **`## 보안 점검 완료`** + **차수** + findings + verdict. Small/Medium에서 통과이고 Medium 이상 지적이 없으면 한 줄로 쓴다

### Quality

The primary `senior-*` skill’s **Quality bar** is mandatory. Generic adjectives, empty Out, “구현 완료” with no paths, or a 직접 확인 가이드 a stranger cannot follow all fail—**rewrite before** the human choice UI. Do not skip Self-check.

**쉬운 말:** 사람에게 보이는 글에 K1–K4, Explore, Document, delta 같은 내부 이름을 쓰지 않고 하는 일을 적는다(`조사`, `문서 정리`, `전체 계획`). 진행 알림 한 줄과 계획 파일 본문도 같다(`K2 확정` → `설계 합의`). Stack·Phase는 처음 나올 때 뜻을 붙인다: `Stack(만드는 방식)`, `Phase(단계)`.

**그림 누락 금지:** Explore / Document / Plan (and kickoff K1 이해·K2/K3/K4) replies that ask the human to look at a 한눈 그림 must include, in **this same message**, a mermaid code fence **and** a one-line `글 흐름: A → B → C`. Asking “바로 위 그림을 보세요” with no diagram in the reply is a fail—draw it, then AskQuestion.

### 마무리 기록 (모든 크기)

대화는 사라지고 파일만 남는다. 결과를 보고하기 **전에** 아래를 맞춰 같은 커밋에 들어가게 한다. 이것 때문에 따로 멈춰 묻지 않는다.

- **명령:** 실행·테스트 방법이 생기거나 바뀌었으면 `AGENTS.md` § 프로젝트 정보를 고친다. 이번에 실제로 돌려 본 명령만 적는다. 승인은 필요 없다.
- **배운 점:** 다음 작업에서도 쓸 내용(되풀이된 실수, 코드만 봐서는 모르는 규칙, 사람이 고쳐 준 방식)이 있을 때만, **최대 2줄**을 `프로젝트 정보에 적어 두면 좋을 점 (원하면 “적어줘”라고 말해 주세요)`로 제안한다. 확인 메뉴가 있으면 직접 확인 가이드보다 **앞**에 둔다. 메뉴 번호로만 답한 것은 동의가 아니다. “적어줘”라고 하면 `allow-commit` 전에 적고, 이미 커밋한 뒤라면 다음 작업의 커밋에 넣는다(그 사이 `next-phase`를 막지 않게 `next-phase` 뒤에 적는다). 사람이 직접 “이건 우리 규칙이야”라고 말한 것은 묻지 않고 적고 알린다. 없으면 아무 말도 하지 않는다. 코드에 보이는 것, 이번에만 쓰는 것, secret·개인정보는 제안하지 않는다. 배운 점이 10줄을 넘으면 합치거나 지울 것을 함께 제안한다.
- **넘길 내용 (Phase가 있는 작업):** 사람 확인 메뉴를 내기 전에 Phase Plan § 다음으로 넘길 내용(정한 것 / 남은 문제 / 다음 할 일)을 이번 Phase 기준으로 새로 쓴다 (오케스트레이터가 쓴다. 첫 줄에 `Phase N 기준`). 각 1–3줄. `next-phase`가 이것을 handoff에 옮기고 새 세션이 읽는다. K4에서 처음 계획을 쓸 때도 채운다.

### Explicit role override

If the user names a senior role this turn (e.g. `시니어 QA로만`, `시니어 디자인 관점으로`), **launch only that agent**. Skip other specialists unless they asked for a sequence (e.g. 설계 후 QA). Still honor Phase step limits (no Implement during Explore) and phase-gate rules. See `guide.md` §2-3.
