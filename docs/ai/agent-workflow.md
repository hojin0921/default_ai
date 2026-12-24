# AI Agent Workflow Guide

**사람용** 운영 가이드. AI 강제 규칙은 `AGENTS.md` / `.cursor/rules/`.
템플릿 구조는 `TEMPLATE.md`.

목표는 Agent를 많이 쓰는 것이 아니라,
**AI가 잘하는 일 ↔ 사람이 판단할 일**을 나누는 것이다.

## 6축

| 축 | 목적 |
|----|------|
| Rules | AI가 지킬 원칙 (`.cursor/rules/`) |
| Skills | 킥오프·Phase·gate 절차 (`.cursor/skills/` · `.claude/skills/` · `.agents/skills/`) |
| Hooks | Cursor: `.cursor/hooks.json` (gate + sessionStart handoff). Claude Code: `.claude/settings.json` (PreToolUse gate + SessionStart handoff). Codex: `.codex/hooks.json`, Antigravity: `.agents/hooks.json` (둘 다 PreToolUse gate + SessionStart handoff. Codex는 첫 사용 때 `/hooks`에서 신뢰) |
| Docs | 프로젝트 지식 |
| Plans | 전체 Plan + Phase 상세 계획 |
| Tests | AI 검증 + 사용자 테스트 |
| Human Review | Plan/단계 승인·사용자 검수 |

## 역할 분담

| AI | 사람 |
|----|------|
| 탐색·문서 초안·계획·구현·자동 테스트·리뷰 초안 | 제품 방향·필수 기능·단계 승인 |
| User Test Guide 작성 · (선택 후) `gate.sh` 대행 | Guide대로 직접 테스트·검수 |
| 결정 지점 선택 UI 제시 (`AskQuestion` 등 가능하면, 없으면 번호 텍스트) | 채팅에서 선택 (또는 동등 터미널 명령) |

## 역할 Skill (시니어 관점)

한 **채팅**을 쓰되, 단계가 되면 오케스트레이터(`project-kickoff` / `delivery-phase` / `phase-gate`)가 해당 **전문 에이전트**를 띄운다.  
역할 Skill(`senior-*`)은 Quality bar다. 기획·디자인·개발·QA·보안 **본문은 그 에이전트가 쓴다**. 오케스트레이터가 Skill만 바꿔 본문을 쓰는 것은 실패. Marketplace 다중 봇은 아니다.

| Skill | 한글 | 주 관점 | 주 산출물 |
|-------|------|---------|-----------|
| `senior-architect` | 시니어 설계 | 아키텍처·경계·데이터·보안·확장 | 구조 메모, ADR 초안, 영향 범위 |
| `senior-pm` | 시니어 기획 | 요구·우선순위·범위·수락 기준·**설계 검수** | Phase 목표, In/Out, 설계 검수 결과, 수락 기준 |
| `senior-design` | 시니어 디자인 | 시각·레이아웃·UX·카피·접근성 | 시각 스펙(Figma 또는 레이아웃·타이포·색), 화면 흐름, 카피 |
| `senior-dev` | 시니어 개발 | 구현·패턴·최소 변경·테스트 가능성 | 코드, 구현 상세 Plan |
| `senior-qa` | 시니어 QA | 검증·회귀·User Test Guide·리스크 | 테스트 계획, UTG, 버그 리포트 |
| `senior-security` | 시니어 보안 | 코드 취약점·secrets·auth·민감 데이터 | 보안 점검 결과 (findings + verdict) |

### Delivery 6단계 ↔ 띄울 에이전트

| 단계 | 전문 에이전트 |
|------|----------------|
| 1 Explore | 설계 → **기획(설계 검수)** |
| 2 Document | 설계 또는 기획 (문서 성격) |
| 3 Plan | 기획 → (UI면) 디자인 |
| 4 Implement | 개발 (디자인 스펙 준수) |
| 5 Verify | QA ∥ (코드 Phase) 보안 1차 병렬 → (Large) 1차→최종 재점검 · (Medium) 1회 |
| 6 Review | QA → 설계 → (마지막 Phase) 보안 |

킥오프: K1 **기획**, K2 **설계(Stack 추천·대안 포함) → 기획(설계 검수) → (UI면) 디자인**, K3 **기획 → 설계**, K4 **기획 → 설계**.  
오케스트레이터 응답에 지금 단계·띄운 에이전트를 밝힌다. 전문 에이전트는 `역할: 시니어 ○○`과 해당 Skill **Quality bar**를 충족한다.

### 명시 호출 우선

사용자가 “시니어 QA로만 …”, “시니어 디자인 관점으로 …”처럼 **역할을 지정**하면 오케스트레이터는 **그 전문 에이전트만** 띄운다.  
지정이 없으면 위 표 / 킥오프 매핑을 쓴다 (Large 기준. Small·Medium의 에이전트 구성은 `delivery-phase` § Task size). 역할 명시 호출 규칙은 Small·Medium에도 동일.  
사람용 예시·FAQ: [`guide.md`](../../guide.md) §2-3 (프로토콜 파일은 Implement에서 맞춤).

목록·트리거: `.cursor/skills/README.md`.

## 계획의 층

| 층 | 내용 | 시점 |
|----|------|------|
| 전체 설계 | 문제·사용자·범위·구조 (`*-design.md` → 합의 후 docs) | 킥오프 K2–K3 |
| Phase Plan | 필수 기능을 Delivery Phase 1…N으로 분할 | 킥오프 K4 |
| Phase 상세 Plan | 해당 Phase를 **어떻게** 구현할지 (6단계 중 3번) | 각 Phase |

작은 새 제품은 K1 뒤에 **간이 킥오프**(설계+Plan 한 번에 승인)로 간다. 기준: `delivery-phase` § Task size.

## 표준 흐름

```
킥오프:
  K1 질문 라운드 → K2 전체 설계 초안·합의 → K3 docs 문서화
  → K4 Phase Plan Draft → Human Review
  → Phase N:
      1 Explore → 2 Document → 3 Plan → (승인)
      → 4 Implement → 5 Verify(+User Test Guide + senior-security Phase diff) → 6 Review
      → (마지막 Phase Review: senior-security branch 전체) → Human Verify
  → 다음 Phase …
```

| 크기 | 흐름 |
|------|------|
| Small | Implement → Verify (spawn 없음, 민감 변경 시 보안 1회) |
| Medium (없던 기능 추가) | Explore → 짧은 Plan → 승인 → Implement → Verify (보안 1회, Review 없음). 작은 새 제품의 간이 킥오프 포함 |
| Large / 킥오프 (새 제품) | K1–K4 후 Phase Plan 승인, **Phase마다 6단계** |
| 기존 앱 Large (스키마·로그인·아키텍처 변경, 여러 Phase) | 영향 조사 → 설계+계획 한 파일 승인 1회 → 구현 → Verify → Review → 사람 확인 1회 |

### Phase 0 vs Delivery Phase vs 킥오프

| 이름 | 의미 |
|------|------|
| 킥오프 K1–K4 | 제품을 만들겠다는 설명으로 시작. 질문·설계 합의·docs·Phase Plan |
| Phase 0 | 제품 없이 bootstrap / 템플릿 docs만 요청할 때 |
| Phase 1…N | 기능 단위 Delivery. Large는 6단계 필수 (Small/Medium은 `delivery-phase` § Task size). Phase 1 Document는 K3 이후 **변경분** |

## Phase Gate (채팅 선택 기본 / 터미널 동등)

클론 후 한 번:

```bash
./scripts/install-hooks.sh
```

전진 채널: **채팅 선택(구조화 질문 UI가 있으면 카드, 없으면 한글 번호) → AI가 `./scripts/gate.sh` 대행**, 또는 사람이 같은 명령을 터미널에서 실행.  
`gate.json` 직접 수정은 금지. 승인 지점은 선택 없이 통과시키지 않는다.

**사람 승인은 4곳뿐이다:** K2 전체 설계(Stack 포함) · K4 전체 계획 · Phase 상세 Plan · Review 뒤 사람 확인. 확인을 통과하면 사람이 커밋하고 “다음”이라고 한다. K1→K2, K3→K4, Explore→Document→Plan, Implement→Verify→Review는 AI가 묻지 않고 이어서 진행하며 한 줄로 알린다. 보완 질문·범위 변경·풀리지 않는 보안 보류처럼 사람만 정할 수 있는 일이 생기면 그때만 멈춘다. 기준: `delivery-phase` § 사람 승인 지점.

버튼 UI가 안 보이면 Agent 모델을 Composer / Claude / GPT 등으로 바꾸거나, 번호 `1`/`2`/`3`으로 고른다.

### 채팅 메뉴 예 (한글 · AskQuestion 라벨 / 번호 공통)

**K1 질문**

한 메시지에 질문 **하나**. 「제안해」 옵션. 답을 받은 뒤 다음 질문. 목록 덤프 금지.  
첫 프롬프트·§3-0에 **구체적으로** 나온 칸은 건너뛴다. 빈·흐린 칸만 묻는다. 흐린 답은 같은 주제로 후속(최대 2). 체크리스트(누구 / 성공 / 지금·나중 / 화면 / 빈·에러 / 데이터 / Out)를 메운 뒤에만 이해 요약.  
프론트·백·DB 언어는 여기가 아니라 **K2 설계**에서 추천·대안 조합으로 고른다.

**K1 이해 요약 후:** 메뉴 없음. 요약과 한눈 그림을 보여 주고 바로 K2 설계 초안으로 간다. 틀린 이해는 K2 메뉴에서 고친다.

**K2 전체 설계 초안 후**

채팅 안 한눈 그림 + **지금 볼 곳** (에디터에서 `.cursor/plans/<이름>-design.md` 열기, Cursor는 `Cmd+P`).  
AskQuestion: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 .cursor/plans/<이름>-design.md 를 연 뒤 어떻게 할까요?`

1. 추천 조합(<이름>)으로 설계를 합의하고, 문서화와 Phase Plan 초안까지 진행해 주세요 (`approve-design`)  
2. 대안 조합(<이름>)으로 설계를 합의하고, 문서화와 Phase Plan 초안까지 진행해 주세요 (`approve-design`)  
3. 설계 내용을 수정해 주세요 (문서화는 아직 하지 않음)  
4. 지금은 보류할게요  

**K3 docs 문서화 후:** 메뉴 없음. 쓴 문서 경로를 알리고 바로 K4로 간다 (`kickoff phase_plan`).

**K4 전체 개발 계획(Draft) 후**

채팅 **안**의 **Phase 한눈 그림**과 **지금 볼 곳** (`.cursor/plans/<이름>.md`, Cursor `Cmd+P`).  
AskQuestion: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 .cursor/plans/<이름>.md 를 연 뒤 어떻게 할까요?`

1. 이 전체 계획을 승인하고, Phase 1 상세 계획(Plan)까지 진행해 주세요 (`approve-plan`)  
2. 계획 내용을 수정해 주세요 (지금은 승인하지 않음)  
3. 지금은 보류할게요. 나중에 이어갈게요  

**이 Phase 상세 구현 계획 후**

채팅 **안**의 **이 Phase 한눈 그림**과 **지금 볼 곳**.  
AskQuestion: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 <Plan 경로> 를 연 뒤 어떻게 할까요?`

1. 이 상세 계획을 승인하고, 이제 구현해 주세요 (`advance implement`)  
   **UI Phase:** human 승인 시 `approve-plan-body` → `approve-design-spec` → `advance implement` (순서). Plan에 `역할: 시니어 디자인` 시각 스펙 없으면 승인·implement 금지.  
2. 상세 계획을 수정해 주세요 (구현은 아직 하지 않음)  
3. 지금은 보류할게요  

**검증(Verify) 후:** 메뉴 없음. QA와 보안 점검을 통과하면 바로 Review로 간다. Small/Medium은 Review가 없으므로 여기서 직접 확인 가이드와 아래 메뉴를 낸다.

**리뷰(Review) 후 — 사람 확인 (Phase에서 한 번)**

채팅에 Verify·Review 결과 요약과 보안 점검 결과, **직접 확인 가이드**(실행 / 확인 / 기대 / 실패 시)를 먼저 넣는다.
마지막 Phase면 **실행 가이드**(준비 / 실행 / 접속)와 **역할 기여**(역할 / 만든 것 / 어떻게 쓰이는지)를 직접 확인 가이드 앞에 넣는다.
AskQuestion: `Phase <번호>을 직접 플레이해 보신 결과는 어떤가요?` (Small/Medium은 Phase가 없으므로 `직접 써 보신 결과는 어떤가요?`)
(화면이 없으면 `직접 확인해 보신 결과는 어떤가요?`)

메뉴 라벨에 커밋을 넣지 않는다. `git commit`은 사람이 직접 한다.

1. 직접 확인해 보니 통과예요. 이 Phase를 마무리해 주세요
2. 아직 문제 있어요. 같은 Phase에서 고쳐 주세요 (같은 메시지에 수정 내용을 이어서 적어도 됨)
3. 지금은 보류할게요

1번 → `approve-verify` → `allow-commit`(잠금만) → 멈춤. 사람이 커밋하고 “다음”이라고 하면 `next-phase` → 다음 Phase 상세 Plan까지 진행한다. 커밋하지 않은 변경이 있으면 `next-phase`가 멈추고 목록을 보여 준다. 마지막 Phase는 커밋한 뒤 “끝”이라고 하면 게이트를 끄고 마친다.
2번 → `advance implement` → 고치고 Verify·Review를 다시 한 뒤 이 메뉴를 다시 낸다.

메뉴에서 수정을 고를 때는 선택 후(또는 번호 `2`와 함께) 수정 프롬프트를 적는다. 수정 후 AI는 선택 UI를 다시 낸다.

### 동등 터미널

| 상황 | 명령 |
|------|------|
| Large 시작·리셋 (설계 미합의. 킥오프 K1 끝에 AI가 실행) | `./scripts/gate.sh on` |
| 전체 설계 합의 | `./scripts/gate.sh approve-design` |
| Phase Plan 단계로 | `./scripts/gate.sh kickoff phase_plan` |
| 전체 Plan 승인 (`design_approved` 필요) | `./scripts/gate.sh approve-plan` |
| 단계 전진 | `./scripts/gate.sh advance implement` (등) |
| 상세 Plan 승인 (step `plan`) | `./scripts/gate.sh approve-plan-body` |
| 사람 확인 통과 (step `review`) | `./scripts/gate.sh approve-verify` |
| 커밋 잠금 해제 (채팅 메뉴 라벨 없음) | `./scripts/gate.sh allow-commit` |
| 다음 Phase | `./scripts/gate.sh next-phase` (+ `.cursor/handoff.md`, Deeplink) |
| handoff 재생성 | `./scripts/gate.sh handoff` |
| Deeplink | `./scripts/gate.sh handoff-url` |
| Small로 해제 | `./scripts/gate.sh off` |

강제 검사 원천은 Plan Status가 아니라 `.git/phase-gate.json` 미러다. `.cursor/gate.json`은 보기용·git 미추적. 게이트 on 동안 게이트 도구 파일 수정 금지 → `gate.sh off` 후.

## 프로젝트 킥오프

Agent Skill: `project-kickoff` (자동 또는 명시).  
바로 Phase Plan을 쓰지 않는다. K1 질문 → K2 설계 합의 → K3 docs → K4 Phase Plan.  
K1 첫 응답에 `guide.md` §3-0 시작 가이드. 설계·기획 단계마다 한눈 그림.

```text
코드 작성하지 말고, 아래 프로젝트 킥오프를 K1부터 진행해.
지금은 질문만. Phase Plan·docs 본문·구현은 하지 마.

## 프로젝트
<!-- 무엇을 만드는지. 비어 있으면 질문으로 채움 -->

## 꼭 들어가야 할 기능
-

## 있으면 좋은 기능 (나중 Phase 가능)
-

## 제약
<!-- 스택, 기한, 플랫폼 등. 없으면 생략 -->
```

K4 Phase Plan 승인 후 **Phase 1을 6단계로** (한 번에 구현 시키지 말 것).  
채팅에서 메뉴 `1`(승인)을 고르거나:

```text
전체 Plan 승인. Phase 1을 6단계로 진행해.
Explore·Document는 묻지 말고 이어서 하고, 상세 Plan에서 멈춰. 승인 전 구현 금지.
```

```text
좋아. 이 계획대로 구현하고 검증·리뷰까지 해. 직접 확인 가이드도 줘. (4–6단계)
```

```text
직접 확인해 보니 통과야. 이 Phase 마무리해.
```

커밋한 뒤:

```text
다음. Phase 2를 상세 Plan까지 진행해.
```

문제 시:

```text
Phase N / 단계에서 문제: …
같은 Phase에서 고치고 Verify·Review를 다시 한 뒤 직접 확인 가이드를 줘.
```

## Phase 6단계 프롬프트

평소에는 필요 없다(자동으로 이어진다). 한 단계만 따로 시키고 싶을 때 쓴다.

**1. Explore**

```text
코드 작성하지 말고 프로젝트를 이해해.
(또는: 이 Phase 관련 코드·요구만 조사해. docs 전체는 읽지 마.)
이해한 내용을 한눈 그림(Mermaid)으로도 보여 줘.
```

**2. Document**

```text
이해한 내용을 문서화해. 관련 docs/README만. 추측으로 TODO 채우지 마.
흐름이 바뀌었으면 한눈 그림도 문서와 채팅에 넣어 줘.
```

**3. Plan**

```text
이 기능을 어떻게 구현할지 계획해.
변경 파일·순서·AI Verify·User Test Guide 초안.
이 Phase 작업 순서 한눈 그림(Mermaid)과 지금 볼 곳(경로·에디터에서 여는 법)을 채팅에 넣고, 승인 전 구현 금지.
```

**4. Implement**

```text
좋아. 이 계획대로 구현해. 이 Phase 범위 밖·다음 Phase 금지.
실행 가능하면 실행 가이드(준비·실행·접속)도 줘.
```

**5. Verify**

```text
테스트하고 검증해. 시니어 QA와 시니어 보안(이 Phase diff)을 병렬로 돌려 점검해.
AI 결과·보안 점검 결과를 줘.
```

**6. Review**

```text
다시 리뷰해. 요구 누락, 버그, 불필요 변경을 찾아줘.
마지막 Phase면 시니어 보안으로 branch 전체 보안 게이트도 해줘.
끝나면 직접 확인 가이드(실행·확인·기대)를 줘. 마지막 Phase면 실행 가이드와 역할 기여도 앞에 줘.
```

## Context

- ❌ 프로젝트 전체 / docs 전부 읽기
- ✅ 현재 Phase·현재 단계 관련만
- **Phase 경계:** `next-phase` / `approve-plan` → `.cursor/handoff.md`. 새 Chat은 **권장**(토큰 절약). **Cursor:** Deeplink + `sessionStart`. **Claude Code:** `SessionStart` (`.claude/settings.json`). **Codex·Antigravity:** `SessionStart` 훅 (`.codex/hooks.json`, `.agents/hooks.json`), 안 돌면 Start prompt. 같은 채팅 이어가기는 Start prompt 붙여넣기.
- 수동: `./scripts/gate.sh handoff` · `./scripts/gate.sh handoff-url`

## Phase 0 (조건부)

제품 설명 없이 bootstrap / 템플릿 docs만 요청할 때만.
제품을 만들겠다고 하면 킥오프 K1부터 (Phase 0으로 가지 않음).
일반 Small은 Docs TODO로 막지 않는다. 킥오프 K3·Delivery Document(2단계)와 혼동하지 않는다.

```text
Phase 0부터. 코드 수정 금지.
docs 초안 + README 개요. 필요 시 전용 rules.
제품 아이디어가 있으면 킥오프 K1(질문)부터.
```

## Anti-patterns

- 프로젝트 설명만 받고 질문·설계 합의 없이 바로 Phase Plan
- 전체 Plan만 승인받고 Phase 1에서 Explore/Document/Plan 없이 바로 구현
- Large Phase 6단계 중 일부를 건너뜀
- 사용자 검수 전 다음 Phase Explore 시작
- 직접 확인 가이드 없이 “직접 플레이해 보세요 / 테스트해달라”만 요청
- 실행 가능한데 실행 가이드(켜는 법) 없이 “구현 완료”만 보고
- 마지막 Phase인데 역할 기여(누가 무엇을) 없이 마무리
- 시니어 역할인데 Quality bar를 무시하고 형용사·한 줄 요약으로 단계를 끝냄
- 설계·기획 단계(K1–K4, Explore/Document/Plan)인데 한눈 그림 없이 승인·다음을 요청
- K1에서 질문 여러 개를 한 메시지에 나열
- 한눈 그림을 보라고 하면서 그 답변에 Mermaid(또는 글 흐름)를 안 그림
- 테스트 삭제로 통과
- `.env` 실제 값을 채팅에 첨부
