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

단계별로 띄우는 에이전트: [`guide.md`](../../guide.md) §2-2.

### 명시 호출 우선

사용자가 “시니어 QA로만 …”, “시니어 디자인 관점으로 …”처럼 **역할을 지정**하면 오케스트레이터는 **그 전문 에이전트만** 띄운다.  
지정이 없으면 단계별 표([`guide.md`](../../guide.md) §2-2)와 `project-kickoff`의 역할 매핑을 쓴다 (Large 기준. Small·Medium의 에이전트 구성은 `delivery-phase` § Task size). 역할 명시 호출 규칙은 Small·Medium에도 동일.  
사람용 예시·FAQ: [`guide.md`](../../guide.md) §2-3 (프로토콜 파일은 Implement에서 맞춤).

목록·트리거: `.cursor/skills/README.md`.

## 계획의 층

| 층 | 내용 | 시점 |
|----|------|------|
| 전체 설계 | 문제·사용자·범위·구조 (`*-design.md` → 합의 후 docs) | 킥오프 K2–K3 |
| Phase Plan | 필수 기능을 Delivery Phase 1…N으로 분할 | 킥오프 K4 |
| Phase 상세 Plan | 해당 Phase를 **어떻게** 구현할지 (6단계 중 3번) | 각 Phase |

작은 새 제품은 K1 뒤에 **간이 킥오프**(설계+Plan 한 번에 승인)로 간다. 최대 3단계로 나눠 만들 때도 같고, 다음 단계는 하나씩 기능 추가로 한다. 기준: `delivery-phase` § Task size.

## 표준 흐름

크기별 흐름과 그림: [`guide.md`](../../guide.md) §0. 기준의 원본은 `delivery-phase` Skill이다.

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

**사람 승인은 4곳뿐이다:** K2 전체 설계(Stack 포함) · K4 전체 계획과 Phase 1 상세(1회로) · Phase 2부터 상세 Plan · Review 뒤 사람 확인. 확인을 통과하면 사람이 커밋하고 “다음”이라고 한다. K1→K2, K3→K4, Explore→Document→Plan, Implement→Verify→Review는 AI가 묻지 않고 이어서 진행하며 한 줄로 알린다. 보완 질문·범위 변경·풀리지 않는 보안 보류처럼 사람만 정할 수 있는 일이 생기면 그때만 멈춘다. 기준: `delivery-phase` § 사람 승인 지점.

버튼 UI가 안 보이면 Agent 모델을 Composer / Claude / GPT 등으로 바꾸거나, 번호 `1`/`2`/`3`으로 고른다.

메뉴 문구와 같은 뜻의 터미널 명령: [`guide.md`](../../guide.md) §4.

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

K4에서 전체 계획과 Phase 1 상세를 함께 승인하면 **Phase 1만** 구현한다 (전 Phase를 한 번에 구현 시키지 말 것). Phase 2부터는 6단계.  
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
- K1에서 가정 없이 질문만 길게 나열 (한 번에 2–3개까지)
- 한눈 그림을 보라고 하면서 그 답변에 Mermaid(또는 글 흐름)를 안 그림
- 테스트 삭제로 통과
- `.env` 실제 값을 채팅에 첨부
