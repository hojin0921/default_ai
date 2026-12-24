---
name: project-kickoff
description: >-
  New product kickoff: question round, then size. Large: overall design
  agreement, docs, Delivery Phase Plan (never implement). Small new product:
  one combined design+plan (간이 킥오프). Use when the user describes a
  project to build, lists must-have features, or starts a new product — even
  one small web page, when the repo has no app code yet.
---

# Project Kickoff

## Roles

| Step | Launch (sequential if several) | Skill Quality bar |
|------|--------------------------------|-------------------|
| K1 Discover | `senior-pm` | `senior-pm` |
| K2 Design | `senior-architect` then `senior-pm` then (`senior-design` if UI) | matching |
| K3 Docs | `senior-pm` (`docs/product.md`) then `senior-architect` | matching |
| K4 Phase Plan + Phase 1 상세 | `senior-pm` then `senior-architect` then (`senior-design` if UI) | matching |

You are the **orchestrator**. Do **not** write K2/K3/K4 specialist bodies yourself. Launch per `delivery-phase` **Specialist launch** (host adapter + Isolation Pass). Input package: K1 answers, paths, previous artifacts. No `.env` secrets.

Start orchestrator replies by naming whom you launched, e.g. `역할: 시니어 기획` after `senior-pm` returns.  
If the user explicitly names one role for the turn, launch **only** that agent (`delivery-phase` / `guide.md` §2-3).  
The launched agent must meet that role skill’s **Quality bar**.

## Instructions

Start every new product with K1, whatever its size. The size is fixed at the end of K1 (**크기 확정**): Large → K2–K4, small → **간이 킥오프**. Do **not** implement app code during kickoff.  
Do **not** skip to K4. Do **not** write a Phase Plan during K1.  
This Skill is for a **new product** only. If the repo already has app code, use `delivery-phase` (Large there = `large.md` § 기존 앱 Large, no kickoff).

**First K1 reply:** show a short friendly **시작 가이드** (`guide.md` §3-0). If they already described the product, use it—do not make them paste the template. Map the first prompt onto §3-0 fields. Skip a field only when the answer is **specific** (who, what done looks like, must-have cut, surface, data/auth, Out). Vague adjectives are holes. Fill every hole with your own **assumption**, show them, and ask only the 2–3 that matter most (K1 Discover). If every §3-0 field is already specific, go to the 이해 요약 without extra questions. The 이해 요약 still restates every checklist item. Tone: kind, short, Korean.

Human approval in kickoff is only at **K2** and **K4** (`delivery-phase` § 사람 승인 지점). K1 → K2 and K3 → K4 continue in the same turn without asking.  
Decision UI at K2/K4 (and for K1 questions): prefer **`AskQuestion`** (or host equivalent); else numbered `1` / `2` / `3`.  
**K1은 한 메시지에 질문 2–3개까지.** 나머지는 가정으로 채워 보여 준다. K2·K4 승인은 질문 하나.  
Do not run `approve-design` / `approve-plan` until they pick an option this turn.

### 한눈 그림 (같은 답변에 반드시)

If you will ask the human to look at a picture, **draw it in this reply first**.  
A prompt like “바로 위 한눈 그림” with no diagram in the same message is a fail.

Order in the message: `역할:` → 짧은 설명 → **한눈 그림 블록** → 지금 볼 곳(해당 시) → AskQuestion.

Required block (copy and fill; do not omit). Use a mermaid fence in the **user-facing** reply, not only in a plan file:

- Heading `## 한눈 그림`
- A `mermaid` code block with `flowchart LR` and 5–12 Korean node labels
- A line `글 흐름: 사람 → 하는 일 → 결과` (always visible if Mermaid does not render)

Never say only “아래 그림과 파일을 확인하세요”. People do not know where “아래” is.

Before the choice UI, always put this block **after** the Mermaid:

```
## 지금 볼 곳
- 그림: 선택 버튼 **바로 위**, 이 답변 안에 그린 Mermaid입니다. 다른 폴더·탭을 찾지 마세요.
- 파일: (파일이 있을 때만) 에디터에서 아래 경로를 여세요. Cursor는 왼쪽 트리 또는 `Cmd+P`(Windows `Ctrl+P`).
  - `.cursor/plans/<실제-파일>.md` — (한 줄: 무엇을 보는지)
```

AskQuestion `prompt` must say the picture is **바로 위**, and name the real path when there is a file, e.g.  
`바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 .cursor/plans/<name>-design.md 를 연 뒤 어떻게 할까요?`

Before every K2, K4, and later Phase detail Plan choice:
1. Put the **한눈 그림 블록** in **this reply** (Mermaid fence + 글 흐름). Do not AskQuestion about a picture that is missing from this message.
2. Also put **지금 볼 곳**.  
At K1 이해 요약, K3, Explore and Document there is no choice UI: still show the 한눈 그림, then continue.

K1 diagram: current understanding (who → does what → result). Unknown = a node `미정`.  
K2 diagram: user journey and/or system (who → what → where). Same figure goes into `*-design.md`.  
K4 diagram: Phase 1→N left-to-right (or top-down) with short titles. Same figure goes into the Phase Plan.  
K3: reuse the agreed K2 diagram in chat; do not invent a new architecture.

K2 합의(추천 또는 대안 조합) → `./scripts/gate.sh approve-design` then K3.  
K3 done → `./scripts/gate.sh kickoff phase_plan` then K4 (no choice needed).  
K4 option 1 → the command sequence in § K4, then Phase 1 Implement. Do **not** run `on` together with `approve-plan` (`on` clears `design_approved`).

### K1 Discover

1. Start with the **시작 가이드** (`guide.md` §3-0 bullets). Optional short Explore of existing repo patterns; do not read all of `docs/`.
2. **가정 먼저, 질문은 나중.** The first reply fills **every** hole in the checklist with a concrete assumption, then asks only what matters:

   ```
   ## 이렇게 이해했어요 (틀린 것만 말씀해 주세요)
   - 누가: …
   - 꼭 필요한 기능: …
   - 저장하는 것: … (가정)
   - 지금은 안 만드는 것: … (가정)

   ## 이것만 정해 주세요
   1. <질문> — 가) <추천> (추천: 이유) / 나) … / 다) …
   2. <질문> — 가) … / 나) …
   “추천대로”라고만 하셔도 됩니다.
   ```
   - **Ask** only when a wrong guess would change what gets built or is hard to undo: who uses it, must-have cut, login and whose data is visible to whom, money or outside services, platform. **Assume** the rest (empty/error states, tone, small limits) and mark it `(가정)`.
   - **2–3 questions per message**, never more than 3. Put the recommended answer first with a short reason. Use AskQuestion with several questions when the host allows it; else the numbered form above. Never paste a list titled “확인이 필요한 질문 (6개)”.
   - Usually **one or two rounds**, at most **three**. Later rounds hold only new holes that the answers opened. If nothing important is open, ask nothing and go to the 이해 요약.
   - **Follow-up:** a vague answer to an important question (“다 / 모두 / 잘 됐으면”) gets **one** deeper question on the same topic inside the next round, then a stated default.
   - “추천대로”, “알아서” = every open question takes the recommended answer. It is not approval of the design.
   - **Cover this checklist** (each item ends as an answer or a stated assumption; none is dropped):
     1. Who it is for (concrete user, not “everyone”)
     2. Primary job / success (what they do → what “done” looks like)
     3. Must-have now vs later (cut)
     4. Surface (web / app / both / CLI)
     5. If UI: key flow screen-by-screen (entry → success). If no UI: say so and skip 6.
     6. If UI: empty / error / fail (what they see)
     7. Login / stored data / none (what is saved, who can see it)
     8. Constraints (deadline, **platform** — web/iOS/Android/CLI/API-only/deploy, must-not) and **Out** (explicitly not building)
     9. Only if it is a game: win/lose and what is fun. Only if visual tone is still unknown and there is UI: look-and-feel in one question (not a brand book)
   - Do **not** ask frontend/backend/DB languages here. They are proposed with the design at **K2** (간이 킥오프: in the plan) — `delivery-phase` § Stack 결정. If they already named a stack, record it. Do ask what decides it when it is still a hole: platform, deploy target, cost limit, languages the human can maintain.  
3. Do **not** write `.cursor/plans/` Phase Plan, `docs/` body, or `src/`.
4. Go to the 이해 요약 only when every checklist item has a specific answer **or** a stated default. A short question round is no permission to leave a hole.  
   Then summarize **every** checklist item (구체 답 또는 `(가정)`), then the **한눈 그림 블록** (Mermaid + 글 흐름) in this reply, then **크기 확정** below and continue in the same turn without asking. The human corrects a wrong understanding at the next choice. Mark every stated default as `(가정)` so it is easy to spot.

   **“나머지는 네 제안대로 정하고 진행해줘”** in K1 = every remaining hole gets a stated default. It is **not** approval of a plan or design the human has not seen: finish the 이해 요약 and 크기 확정, then still stop at the 간이 킥오프 plan or K2.

   If something is still ambiguous after three rounds, state defaults for the rest and proceed.

### 크기 확정 (K1 직후, 같은 턴)

1. 이해 요약 뒤에 한 줄로 알린다: `크기: Medium(간이 킥오프) | Large — <이유>. 바꾸려면 말씀해 주세요.`
   - **간이 킥오프**: 화면 1–2개, 최대 3단계, 서버·로그인·DB 스키마·외부 연동 없음을 **모두** 만족. 사람이 “나눠서 만들자”고 해도 이 조건이면 간이다. “나누면 Large”라고 안내하지 않는다.
   - 하나라도 아니거나 애매하면 **Large**.
2. `./scripts/gate.sh status`를 본다.
   - 꺼져 있고 Large → Agent가 바로 `./scripts/gate.sh on` (승인이 아니라 잠금을 거는 일이라 묻지 않는다). 그다음 K2.
   - 꺼져 있고 간이 → 그대로 둔다.
   - 이미 켜져 있고 이번 킥오프의 것이 아니면(다른 Phase 진행 중) → `on`/`off` 하지 말고 이어갈지 새로 시작할지 묻는다.

### 간이 킥오프 (Medium)

1. `senior-pm`이 **짧은 설계+Plan 한 파일** `.cursor/plans/<short-name>.md`를 혼자 쓴다. 조사할 코드가 없으니 `senior-architect`는 띄우지 않는다. 물을 것이 없으면 이해 요약과 한 번에 쓴다. 색·글자·간격은 `senior-design`의 화면 스펙에만 쓰고, 디자인이 찾은 빈 곳(수용 기준·테스트 표 포함)은 디자인이 같은 파일의 그 줄을 바로 고친 뒤 무엇을 고쳤는지 알린다. 이것 때문에 `senior-pm`을 다시 띄우지 않는다. 사람만 정할 수 있는 것은 메뉴 위에 묻는다. 상한과 승인 전 확인: `delivery-phase` § 계획 문서. 내용: 목표·In/Out, 화면과 흐름, 저장 데이터, **제안 Stack**(추천 조합과 이유, 대안 한 줄. 사람이 말한 언어가 있으면 그것), 파일·순서, 테스트, 직접 확인 가이드 초안. **화면 스펙 시점:** 화면 2개면 승인 전에 `senior-design` 짧은 스펙을 붙인다. **화면 1개면 승인 뒤로 미룬다**: 계획에는 배치 그림(ASCII)과 분위기 한 줄만 넣어 묻고, 승인받으면 `senior-design`이 같은 파일에 스펙을 쓴 다음 구현한다. 스펙을 쓰다가 승인한 동작을 바꿔야 하면 멈추고 묻는다. K2 설계 파일·K3·K4를 따로 만들지 않는다.
2. **한눈 그림** + **지금 볼 곳** 뒤에 묻는다 (승인 1회): `1. 이대로 만들기` / `2. 수정` / `3. 보류` / `4. Large로 나눠서 진행`.
   - 4 → `./scripts/gate.sh on` 후 K2. 이 파일 내용을 설계 초안의 입력으로 쓴다.
3. 승인 = 제안 Stack도 확정. 다시 묻지 않고 `docs/architecture.md`에 적은 뒤 → 구현 → 검증(`senior-qa` ∥ `senior-security` 1회) → 결과 확인 1회. `docs/product.md`·`docs/architecture.md`·README는 구현과 함께 짧게 채운다.
4. **여러 단계로 나눌 때:** 이 계획은 **첫 단계만** 자세히 쓴다. 다음 단계는 `다음 단계` 절에 한 줄씩 쓰고(사람이 한 단계로 묶은 기능은 더 쪼개지 않는다), 첫 단계에서 미리 정해야 하는 것(저장 형식 등)만 덧붙인다. 첫 단계가 통과하고 사람이 커밋한 뒤 “다음”이라고 하면, 다음 단계를 이미 있는 앱의 **기능 추가**(`delivery-phase` Medium)로 시작한다. 결과 메뉴에서 통과를 고르면 `커밋한 뒤 “다음”이라고 하시면 <다음 단계>를 계획합니다`를 한 줄로 알린다. 게이트는 켜지 않는다.
5. 도중에 서버·로그인·스키마가 필요해지거나 단계가 3개를 넘으면 멈추고 `크기 올림`을 묻는다.

### K2 Design (Large)

1. Launch **`senior-architect`** (structure, data, boundaries). Then **`senior-pm`** — **설계 검수** (`delivery-phase` § Explore design review와 동일: verdict · 보완 질문 · architect delta · PM 재검수). The architect also proposes the **Stack**: 추천 조합 1개와 대안 조합 1개 (`delivery-phase` § Stack 결정); the PM review checks them against Constraints. If the product has **UI**, launch **`senior-design`** for UX outline (flows, screen list — not final Implement spec). Orchestrator does not write K2 body.
2. Create `.cursor/plans/<short-name>-design.md` from `.cursor/plans/_design-template.md` from specialist output.  
   **Stack:** if the human already named languages, copy them (no alternative). Otherwise fill 추천 and 대안 with reason, downside and cost/deploy difference. The human picks one in the menu below; nothing is final before that.
3. Do **not** write Phase Plan (`_template.md`) or fill `docs/` yet.
   **메뉴를 내기 전에** (`delivery-phase` § 계획 문서): 검토에서 나온 빈 곳을 파일에 반영하고, 추천 조합의 전제를 확인하고, 줄 수를 맞춘다. 조합 때문에 생기는 데이터·보안 위험은 비교표의 단점에도 쓴다.
4. End with the **한눈 그림**, then **지금 볼 곳** (path + how to open), then:

   AskQuestion prompt: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 .cursor/plans/<short-name>-design.md 를 연 뒤 어떻게 할까요?`

   1. 추천 조합(<이름>)으로 설계를 합의하고, 문서 정리와 전체·1단계 계획까지 진행해 주세요  
      → 설계 파일 Stack에 확정 표시, `./scripts/gate.sh approve-design`, then K3 and K4 Draft  
   2. 대안 조합(<이름>)으로 설계를 합의하고, 문서 정리와 전체·1단계 계획까지 진행해 주세요  
      → 설계 파일의 Stack과 그에 따라 달라지는 구조를 대안으로 고친 뒤 1과 같다  
   3. 설계 내용을 수정해 주세요 (문서화는 아직 하지 않음)  
   4. 지금은 보류할게요  

   Put a short comparison (조합 / 이유 / 단점 / 비용·배포) right above the menu. If the human already named the stack, drop option 2. If they type another combination, revise the design for it and show the menu again.

### K3 Docs

1. Write agreed design into `docs/` (no guesswork beyond the design file):
   - `docs/product.md` (users, must-have, journeys, Out)
   - `docs/architecture.md` (structure, data, boundaries, integrations, the **Stack agreed at K2**; include the K2 mermaid)
   - `docs/security.md` if security decisions exist (no secrets)
   - `docs/README.md` status
   Leave development/testing/deployment TODO if unknown.
2. Mark `*-design.md` Status **Documented** (optional).
3. Do **not** write Phase Plan before the docs are done.
4. Notice line: `✔ 문서 정리 완료 → 전체·1단계 계획 작성` (no `K3`, `K4`). End with the agreed K2 **한눈 그림** (do not invent a new one), then **지금 볼 곳** of every docs path written this step. Then run `./scripts/gate.sh kickoff phase_plan` and continue to K4 without asking. If writing the docs shows that the agreed design must change, stop and ask instead.

### K4 Phase Plan + Phase 1 상세

전체 계획과 Phase 1 상세 계획을 이어서 쓰고 **한 번에** 승인받는다. 전체 계획만 따로 묻지 않는다.

1. Launch `senior-pm` **once** for both files: `.cursor/plans/<short-name>.md` from `.cursor/plans/_template.md`, and `.cursor/plans/<short-name>-phase1.md` (files, order, tests, 직접 확인 가이드 draft). The design is not repeated in either.
2. Map every must-have feature to Delivery **Phase 1…N** (dependency, risk, demoable slices).
3. For each Phase, fill Goal, In/Out, AI Verify, User Test Guide draft, 실행 가이드 draft (or “실행 대상 없음”), and the 6-step checklist. Leave **역할 기여** rows empty until Review / last Phase. Fill **다음으로 넘길 내용** (decisions made in K1–K2, open problems, what Phase 1 does first): it goes into the first handoff.
4. Add a **한눈 그림** (Mermaid flowchart Phase 1→N, short titles, arrows = 순서·의존). Put it in the plan file and in chat.
5. `senior-architect` reads both files against the design (structure, file order, missed edge cases) and fixes gaps in place. It does not re-run checks `senior-pm` already did; a new check only for a premise nobody confirmed, at most one or two minutes. If Phase 1 has UI, `senior-design` then writes the visual spec `.cursor/plans/<short-name>-phase1-design-spec.md`. No separate Explore / Document round for Phase 1 (`delivery-phase` `large.md` § 새 제품의 Phase 1).
6. Set Status to **Draft**. No Delivery Phase work before the approval.
7. End with the Phase **한눈 그림**, then **지금 볼 곳** (전체 계획, 1단계 상세, 화면 스펙), then:

   AskQuestion prompt: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 .cursor/plans/<short-name>.md 를 연 뒤 어떻게 할까요?`

   1. 전체 계획과 1단계 상세 계획을 승인하고, 1단계를 만들어 주세요  
      → in this order, stop at the first failure: `approve-plan` → `advance document` → `advance plan` → `phase-ui true|false` → `approve-plan-body` → (UI면) `approve-design-spec` → `advance implement`, then **`senior-dev`**  
   2. 계획 내용을 수정해 주세요 (지금은 승인하지 않음)  
   3. 지금은 보류할게요. 나중에 이어갈게요  

## Out of scope

- Writing application code before the approval (Large: K4, 간이: the combined plan)
- Skipping K1, or K2–K3 when the size is Large
- Skipping to Implement
- Editing `.cursor/gate.json` directly, or passing a human approval point (K2, K4) without an explicit human chat choice
