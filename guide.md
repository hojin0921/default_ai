# 템플릿 사용 가이드

이 저장소는 **앱 스캐폴드가 아니라** AI와 같이 개발하기 위한 **프로토콜 템플릿**이다.  
Cursor, Claude Code, Codex, Antigravity에서 같은 킥오프·크기별 단계·게이트로 일한다. 일상 작업 기본은 Small/Medium이고, 6단계는 Large만 탄다.  
Rules · Skills · Hooks · Plans · Gate가 레포에 들어 있다.

상세 프롬프트 모음: [`docs/ai/agent-workflow.md`](docs/ai/agent-workflow.md)  
구조 설명: [`TEMPLATE.md`](TEMPLATE.md)

---

## 빠른 시작 (이것만 읽어도 됩니다)

**1. 준비** (한 번. `new-project`로 만든 프로젝트는 자동으로 되어 있으니 건너뜁니다)

```bash
./scripts/install-hooks.sh        # Windows: scripts\install-hooks.cmd
```

<!-- template-only:start -->
새 프로젝트는 이 템플릿 폴더에서 만듭니다: `./scripts/new-project.sh ~/Desktop/my-app` (Windows: `.\scripts\new-project.ps1`)

<!-- template-only:end -->
**2. 폴더를 AI 도구로 열고 평소처럼 말합니다.** 크기는 AI가 정해서 첫 줄에 알려 줍니다. 다르면 말씀하시면 됩니다.

| 하고 싶은 일 | 이렇게 말하기 | AI가 하는 일 | 내가 하는 일 |
|---|---|---|---|
| 고치기 (Small) | `저장 버튼에 오타가 있어. 고쳐줘` | 바로 고치고 테스트 | 결과 확인 |
| 기능 추가 (Medium) | `목록에 검색 넣어줘` | 짧은 계획 → 구현 → 점검 | 계획 승인, 결과 확인 |
| 새로 만들기 | `동네 모임 일정 앱 만들고 싶어` | 이해한 내용과 가정을 보여 주고 중요한 것만 2–3개 질문 | 답하기(`추천대로`도 됨), 설계·계획 승인, 써 보고 확인 |
| 큰 변경 (Large) | `회원 정보에 전화번호도 저장해줘` | 어디에 영향이 있는지 조사 → 계획 → 구현 → 점검·리뷰 | 계획 승인, 써 보고 확인 |

**3. 승인할 때** 번호(`1`)나 버튼으로 고릅니다. 고치고 싶으면 내용을 그냥 적으면 됩니다. 기능 추가(Medium)가 급하면 `묻지 말고 바로 해줘`라고 하면 계획 승인을 건너뜁니다. 새로 만들기와 큰 변경의 승인, 그리고 점검은 건너뛰지 않습니다.

**4. 다 됐으면** 써 보고 `통과`를 고른 뒤 커밋(변경 저장)은 직접 합니다. 큰 작업은 `통과`를 골라야 커밋이 풀립니다. 커밋한 뒤 남은 단계(Phase)가 있으면 `다음`, 마지막이면 `끝`이라고 말합니다.

**막혔을 때:** AI에게 `왜 막혔어?`라고 묻거나 `./scripts/gate.sh status`(Windows: `scripts\gate.cmd status`)를 봅니다. 큰 작업이 진행 중이면 끄지 마세요. 끄면 보호가 풀리고, 다시 켜면 승인을 처음부터 받습니다. 진행 중인 큰 작업이 없는데 막힐 때만 `./scripts/gate.sh off`(Windows: `scripts\gate.cmd off`)로 끕니다.

자주 쓰는 명령과 우리 팀 규칙은 `AGENTS.md` § 프로젝트 정보에 적어 두면 AI가 매번 먼저 봅니다.

아래부터는 필요할 때 찾아보는 상세 설명입니다.

---

## 0. 전체 흐름 한눈에

템플릿으로 프로젝트를 만들 때 **사람이 거치는 길**과 **AI(전문 에이전트)가 도는 길**을 한 번에 본다.

### 0-1. 큰 그림 (준비 → 킥오프 → Phase 반복 → 완료)

```mermaid
flowchart TB
  subgraph prep["① 준비"]
    COPY[템플릿 복사·new-project]
    HOOK[install-hooks]
    COPY --> HOOK
  end
  subgraph kick["② 킥오프 K1–K4"]
    K1[K1 질문]
    K2A[K2 설계 초안\n시니어 설계]
    K2PM[K2 설계 검수\n시니어 기획]
    K3[K3 docs]
    OK2[사람 승인 · 설계]
    K4[K4 전체 계획\n+ Phase 1 상세]
    OK[사람 승인 · 계획]
    K1 --> K2A --> K2PM --> OK2 --> K3 --> K4 --> OK
  end
  subgraph loop["③ Delivery Phase 1…N"]
    EXP[Phase 2부터 Explore\n설계→PM 검수]
    PLAN[Document→Plan · 사람 승인]
    REST[Implement→Verify→Review\n마지막 Phase는 전체 보안 추가]
    HV[사람 확인 1회 · 커밋]
    EXP --> PLAN --> REST --> HV
  end
  subgraph endflow["④ 끝"]
    DONE[개발 완료]
  end
  HOOK --> K1
  OK --> REST
  HV -->|다음 Phase| EXP
  HV -->|마지막 Phase| DONE
```

글 흐름: **준비** → **킥오프(K1 질문 → K2 설계 → PM 설계 검수 → docs → 전체 계획+Phase 1 상세 승인)** → **Phase 1 구현 → 사람 확인 1회 → 커밋** → **Phase 2부터 6단계 → 사람 확인 1회 → 커밋** → (마지막 Phase는 Review에 **branch 보안** 추가) → **완료**

**K2·Explore 공통:** 시니어 설계 **초안** → 시니어 기획 **설계 검수** → (보완 필요 시 질문·설계 수정·재검수) → 다음 단계.

| 크기 | 흐름 |
|------|------|
| **Large · 새 제품** | 위 그림 전체 |
| **Large · 기존 앱** | 영향 조사 → 설계+계획 한 파일 승인 → Implement → Verify → Review → 사람 확인 (킥오프 없음, 한 Phase면 승인 2회. §3-9) |
| **Medium** | Explore → 짧은 Plan → Implement → Verify (에이전트 4개 안팎, 보안 1회, 승인 2회) |
| **작은 새 제품 (간이 킥오프)** | K1 질문 → 설계+Plan 한 파일 승인 → Implement → Verify (Medium과 같은 에이전트·보안, 승인 2회) |
| **Small** | Implement → Verify (에이전트 없음, 로그인·입력 처리·설정 등을 건드릴 때만 보안 1회 (§0-3), 승인 1회) |

크기 기준·세부는 `delivery-phase` Skill § Task size. **기본은 Small/Medium.** 이미 있는 동작을 바로잡으면 Small, 없던 기능을 추가하면 파일 하나여도 Medium(AI가 짧은 계획을 먼저 보여 주고 승인을 기다립니다. 급하면 `묻지 말고 바로 해줘`라고 하면 됩니다). 앱 코드가 아직 없는 저장소에서 만들어 달라는 요청은 작아도 새 제품이고, K1 질문 뒤에 정한다: 화면 1–2개·최대 3단계·서버/로그인/스키마/외부 연동 없음이면 간이 킥오프, 아니면 Large. 파일을 바꾸는 작업이면 AI가 첫 응답(새 제품은 K1 끝)에 `크기:`를 알리니 다르면 말하면 됩니다. 애매하면 한 단계 위. 속도를 위해 Quality bar·테스트·직접 확인을 낮추지 않습니다. 작업 중 크기가 커지면 AI가 멈추고 올릴지 묻습니다.

---

### 0-2. Phase 6단계 + 전문 에이전트 (Large)

Large Phase 안에서 **건너뛰지 않는** 순서. 새 제품의 Phase 1은 킥오프(K2 설계·K3 문서·K4 상세 계획)가 앞의 세 단계를 대신한다. Small/Medium은 §0-1 크기 표를 따른다. 사람은 **꼭 필요한 승인 지점**에서만 **채팅 선택**(또는 번호)을 하고, 나머지 단계는 AI가 묻지 않고 이어서 진행한다.

| 사람이 승인하는 곳 | 자동으로 넘어가는 곳 |
|---|---|
| K2 전체 설계(개발 언어 포함) · K4 전체 계획과 Phase 1 상세(1회로) | K1 이해 요약 → K2, K3 docs → K4 |
| Phase 2부터 상세 Plan (코드 쓰기 직전) | Phase 2부터 Explore → Document → Plan |
| Review 뒤 사람 확인 1회 (통과 → 커밋 → “다음”) | Implement → Verify → Review, 다음 Phase Explore → Plan |

자동 구간에서도 보완 질문, 범위·크기 변경, 풀리지 않는 보안 보류·테스트 실패가 있으면 멈추고 묻는다. 원문: `delivery-phase` § 사람 승인 지점.

```mermaid
flowchart LR
  E["1 Explore\n설계→기획 검수"]
  D["2 Document\n설계/기획"]
  P["3 Plan\n기획→UI면 디자인"]
  I["4 Implement\n개발"]
  V["5 Verify\nQA ∥ 보안"]
  R["6 Review\nQA→설계"]
  H[사람 확인 · 커밋]
  E --> D --> P --> I --> V --> R --> H
```

```mermaid
flowchart TB
  Arch[시니어 설계 · Explore 초안] --> PM[시니어 기획 · 설계 검수]
  PM --> V{충분?}
  V -->|보완 필요| Q[보완 질문 → 사람]
  Q --> Rev[설계 · delta]
  Rev --> PM
  V -->|설계 충분| Next[Document로]
```

글 흐름: **설계 초안** → **기획 검수** → (보완 필요면 **질문→설계 수정→재검수**) → **Document**

| # | 단계 | 전문 에이전트 | 사람 |
|---|------|---------------|------|
| 1 | Explore | 시니어 설계 → **시니어 기획(설계 검수)** | 승인 없음 · (보완 시) 질문 답 |
| 2 | Document | 설계/기획 | 승인 없음 |
| 3 | Plan | 기획 → (UI) 디자인 | **Plan 승인** (Explore·docs 요약도 함께 확인) |
| 4 | Implement | 개발 | 승인 없음 · 실행 가이드로 켜 보기 |
| 5 | Verify | QA ∥ 보안 병렬 (§0-3) | 승인 없음 |
| 6 | Review | QA → 설계 → (마지막) 보안 | **직접 확인 후 선택** (Phase에서 한 번) → 통과면 커밋 → “다음” |

---

### 0-3. 보안 점검은 몇 번 하나

| 작업 | 횟수 |
|------|------|
| Small | 로그인·secret·입력 처리·파일/셸·dependency·설정을 건드릴 때만 1회 |
| Medium | 1회 |
| Large, 일반 변경 | Phase마다 1회 |
| Large, **민감 변경** (로그인·권한, 결제, 개인정보, secret, 파일 업로드, 외부 입력 처리, 배포 설정 등) | 2회 (1차 → 최종 재점검) |
| 마지막 Phase의 branch 전체 점검 | 위와 같은 횟수. Phase가 하나뿐이고 branch에 다른 변경이 없으며 점검한 코드가 그대로면 생략 |

- 문제가 나오면(보류) 고친 뒤 같은 범위를 처음부터 다시 봅니다. 통과한 뒤 코드가 바뀌어도 다시 봅니다.
- 점검할 때마다 채팅에 **`## 보안 점검 시작`** → **`## 보안 점검 완료`**가 나옵니다. 건너뛸 때는 **`## 보안 점검 생략`**과 이유가 나옵니다.
- 더 보고 싶으면 언제든 `시니어 보안으로 한 번 더 점검해`라고 하면 됩니다.

원문: `delivery-phase`의 `large.md` § Security review.

---

### 0-4. 한 채팅 · 오케스트레이터

```mermaid
flowchart LR
  U[사람 · 채팅 하나] --> O[오케스트레이터]
  O --> Spawn[전문 에이전트 띄움]
  Spawn --> PM[기획]
  Spawn --> Arch[설계]
  Spawn --> Des[디자인]
  Spawn --> Dev[개발]
  Spawn --> Q[QA]
  Spawn --> Sec[보안]
  O --> Gate[선택 UI → gate.sh]
  Gate --> U
```

글 흐름: **오케스트레이터가 해당 시니어 에이전트 spawn** → **산출물** → (승인 지점이면 **사람 선택**) → (gate) **다음 단계**

---

### 0-5. Chat handoff (Phase 경계 · 새 Chat 권장)

긴 프로젝트는 **한 채팅에 Phase를 계속 쌓으면 토큰이 늘어납니다.** Phase 경계에서 **새 Agent/Chat**으로 넘기는 **반자동 handoff**가 있습니다.

```mermaid
flowchart LR
  HV[사람 확인 · 커밋 · 다음] --> NP[next-phase]
  NP --> H[.cursor/handoff.md]
  H --> D{도구}
  D -->|Cursor| DL[Deeplink 클릭]
  D -->|Claude Code| CC["/clear 또는 새 세션"]
  D -->|Codex·Antigravity| PS[Start prompt 붙여넣기]
  DL --> SS[sessionStart / SessionStart 훅]
  CC --> SS
  PS --> AG[AGENTS.md 규칙]
  SS --> EXP[Phase N+1 Explore]
  AG --> EXP
```

| 시점 | gate 명령 | 생성물 |
|------|-----------|--------|
| K4 Plan 승인 → Phase 1 | `approve-plan` | `.cursor/handoff.md` |
| Phase N 통과 → N+1 | `next-phase` | `.cursor/handoff.md` (갱신) |
| 수동 재생성 | `handoff` | `.cursor/handoff.md` |

**도구별 새 세션 (공통: `.cursor/handoff.md` + `.cursor/gate.json`)**

| 도구 | 원클릭 | 자동 주입 | 사람이 할 일 |
|------|--------|-----------|--------------|
| **Cursor** | Deeplink (`handoff-url`) | `sessionStart` (`.cursor/hooks.json`) | 링크 클릭 → 전송 확인 |
| **Claude Code** | — | `SessionStart` (`.claude/settings.json`) | 새 세션 또는 `/clear` (또는 Start prompt 붙여넣기) |
| **Codex / Antigravity** | — | `SessionStart` (`.codex/hooks.json` · `.agents/hooks.json`). 안 돌면 `AGENTS.md`대로 첫 턴에 읽음 | 새 Agent chat (Codex는 첫 사용 때 `/hooks`에서 신뢰). 요약이 없으면 Start prompt 붙여넣기 |

**공통 흐름**

1. Review 후 메뉴(§4-2 ④) **1번(통과)** → 커밋 → “다음” → `next-phase`
2. 기본은 **같은 채팅에서 바로** 다음 Phase의 Explore → Document → Plan까지 진행한다 (토큰은 계속 쌓임)
3. 토큰을 아끼려면 “새 Chat으로 할게”라고 말한다 → **## 새 Chat handoff**(Start prompt + 도구별 안내) → 위 표대로 **새 세션** (**권장**, 필수 아님)

`install-hooks` 실행 시 Cursor·Claude Code handoff 훅 Python 경로가 맞춰집니다. `.cursor/handoff.md`는 gitignore. 상태는 `.cursor/gate.json`.

handoff에는 Phase Plan의 **다음으로 넘길 내용**(정한 것·남은 문제·다음 할 일)이 함께 들어갑니다. AI가 사람 확인을 받기 전에 채우므로, 확인할 때 한번 읽어 보세요.

---

## 1. 준비 (복사/클론 후 한 번)

이 템플릿의 **게이트·훅·스크립트**는 Python으로 동작한다. OS마다 **설치 항목**과 **PATH(터미널에서 명령을 찾을 수 있는지)** 가 맞아야 한다.

### OS별 필수 설치

| 항목 | macOS | Windows | Linux |
|------|-------|---------|-------|
| **Python 3.8+** | 필수 | 필수 | 필수 |
| **Git** | 필수 | 필수 | 필수 |
| **AI 도구** | Cursor 등 (택 1) | 동일 | 동일 |
| **bash** | 기본 (Terminal) | Git Bash 또는 WSL (`.sh` 쓸 때) | 기본 |
| **rsync** | 선택 (수동 복사 시) | 불필요 (`new-project` 사용) | 선택 (수동 복사 시) |

**Python이 필요한 이유:** gate CLI · Cursor 쓰기/커밋 차단 훅 · git pre-commit · `new-project` / `install-hooks` 스크립트.

**Git이 필요한 이유:** `git init` · pre-commit 훅 · `install-hooks`가 `.git/hooks/`에 훅 설치.

#### macOS

1. **Python 3.8+** — [python.org](https://www.python.org/downloads/) 또는 `brew install python`  
   - 터미널에서 **`python3`** 가 PATH에 있어야 한다. (`python`만 있거나 없으면 `install-hooks` 전에 확인)  
2. **Git** — Xcode Command Line Tools (`xcode-select --install`) 또는 Homebrew `git`  
3. **Cursor** (또는 Claude Code / Codex / Antigravity) — Phase Gate **쓰기 차단**은 네 도구 모두 훅으로 한다 (Codex는 `/hooks`에서 신뢰 필요)

**PATH 확인 (새 터미널에서):**

```bash
python3 --version    # Python 3.8.x 이상
git --version
```

#### Windows

1. **Python 3.8+** — [python.org](https://www.python.org/downloads/) 설치 시  
   - **“Add python.exe to PATH”**(또는 *Add Python to environment variables*) **반드시 체크**  
   - 설치 후 **CMD·PowerShell·Cursor 터미널을 새로 연다** (PATH 반영)  
   - 터미널에서 **`python`** 이 PATH에 있어야 한다. (`py -3`만 되는 경우도 있음 — `install-hooks`가 맞춤)  
2. **Git for Windows** — [git-scm.com](https://git-scm.com/download/win) (설치 시 “Git from the command line” 권장)  
3. **Cursor** — 훅·Agent Shell이 Python을 찾으려면 **Cursor를 Python 설치·PATH 설정 후** 실행하는 것이 안전하다  

**PATH 확인 (CMD 또는 PowerShell):**

```bat
python --version
git --version
```

`python`이 없고 `py`만 있을 때:

```bat
py -3 --version
```

→ `scripts\install-hooks.cmd` 실행 시 `hooks.json`에 쓸 명령을 OS에 맞게 잡는다. 그래도 Agent gate는 **`python scripts/_gate_cli.py`** 형식을 쓴다 (`py` 래퍼는 Agent Shell에서 불안정할 수 있음).

#### Linux

1. **Python 3.8+** — 배포판 패키지 (`python3`, `python3-pip` 등) 또는 pyenv  
   - **`python3`** 가 PATH에 있어야 한다  
2. **Git** — `git` 패키지  
3. **Cursor** 등 — 동일  

**PATH 확인:**

```bash
python3 --version
git --version
```

### PATH가 안 맞을 때 (공통)

| 증상 | macOS / Linux | Windows |
|------|---------------|---------|
| `python3` / `python` not found | Python 재설치 또는 PATH에 설치 경로 추가 | 설치 시 **Add to PATH** 다시 체크 후 터미널·Cursor 재시작 |
| Cursor 훅 실패 (exit 127) | `python3 scripts/cursor_hook.py gate_check` 수동 실행 | `python scripts/cursor_hook.py gate_check` — 실패하면 PATH |
| gate / install-hooks 실패 | `./scripts/install-hooks.sh` 대신 `python3 scripts/install_hooks.py` | `python scripts/install_hooks.py` |

**한 번 더:** 클론·복사 후 **`install-hooks`** 를 OS에 맞게 실행하면 Git pre-commit과 Cursor 훅용 Python 명령이 정리된다 (아래 표 참고).

---

<!-- template-only:start -->
폴더를 통째로 복사하면 **`.git`까지 같이 가서** 원래 원격(origin)에 연결된 채로 복제된다.  
새 프로젝트로 쓰려면 **git 이력을 끊고** 새로 시작하는 것이 맞다.

### 권장: 스크립트 한 번 (가장 쉬움)

템플릿 폴더(`default_ai`)에서:

**macOS / Linux / Git Bash**

```bash
./scripts/new-project.sh
# 또는
./scripts/new-project.sh ~/Desktop/my-new-project
```

**Windows (CMD)**

```bat
scripts\new-project.cmd
scripts\new-project.cmd C:\Users\you\Desktop\my-new-project
```

**Windows (PowerShell)**

```powershell
.\scripts\new-project.ps1
.\scripts\new-project.ps1 $env:USERPROFILE\Desktop\my-new-project
```

- **부모 폴더** (예: `~/Desktop` · `%USERPROFILE%\Desktop`)와 **새 프로젝트 이름**을 물어본다  
- **폴더가 없으면 생성**, **있으면 그 안에** 템플릿 복사 (이전 실패로 일부만 있어도 재실행 가능)  
- `.git` · `.cursor/gate.json`(템플릿 개발 상태) · 템플릿 전용 파일(`.github/`, `scripts/_verify_phase_gate.py`, `new-project` 스크립트) 제외하고 복사 (`guide.md`도 복사)  
- **`.gitignore.project` → `.gitignore`** 로 교체. AI 규칙·스킬·계획은 **커밋**하고, 게이트 상태·handoff·개인 설정(MCP 설정 포함)·`.env`·백업은 제외한다  
- **AI 파일을 커밋하지 않으려면** 끝에 `--local-only`를 붙인다: `./scripts/new-project.sh ~/Desktop/my-app --local-only`. 예전 템플릿으로 만든 프로젝트는 `.gitignore`의 기존 줄을 지우지 않으므로 계속 로컬에만 남는다. 커밋으로 바꾸려면 **먼저** `new-project`를 다시 실행하고(개인 설정 제외 줄이 추가된다), `.gitignore`에서 `.gitignore.project-local`에 있는 줄을 **모두** 지운다. 일부만 지우면 훅 설정만 커밋되고 스크립트가 빠져 클론에서 훅이 실패할 수 있다  
- **`.vscode/settings.json.project` → `.vscode/settings.json`** 로 교체 (Cursor 왼쪽 탐색기에서 AI 파일 숨김). 적용 후 **창 새로고침** (`Cmd+Shift+P` → `Developer: Reload Window`)  
- **`README.md`·`docs/`** 는 빈 양식(`.project-skeleton/`)으로 시작. 킥오프·구현 때 채운다  
- `git init` → 훅 설치 → gate status 까지 자동 실행  
- **이미 파일이 있는 폴더**면 병합: `.gitignore`는 없는 줄만 추가, `AGENTS.md`·`CLAUDE.md`는 기존 규칙을 위에 두고 템플릿 규칙을 표시 구역(`ai-template:start`~`end`)으로 뒤에 추가(다시 실행하면 그 구역만 갱신), `README.md`·`.vscode/settings.json`·`.env.example`·`.cursorignore`는 유지, `.claude/settings.json`·`.cursor/hooks.json`은 백업 후 유지(install-hooks가 우리 훅만 병합), 나머지 겹치는 파일은 `.template-backup-<시각>/`에 백업 후 덮어씀. 예전 템플릿으로 만든 프로젝트면 `AGENTS.md`·`CLAUDE.md`에 직접 추가한 줄을 찾아 위쪽에 옮기고(`AGENTS.md` § 프로젝트 정보에 채운 내용은 그 자리에 그대로 둔다. 템플릿 git 이력이 없으면 경고만), 제품에서 실행할 수 없는 템플릿용 `.github/workflows/verify.yml`은 백업 후 제거(직접 고친 파일은 두고 경고). 심볼릭 링크·폴더 밖 경로·같은 이름 폴더는 건드리지 않고 목록을 출력하며, git init·install-hooks·gate status 없이 종료 코드 1  
- Python은 `python3` → `python` 순으로 찾는다 (Windows `.cmd`/`.ps1`은 `py -3` 우선)  

<!-- template-only:end -->
### 클론만 한 경우 (한 번)

| OS | 명령 |
|----|------|
| macOS / Linux / Git Bash | `./scripts/install-hooks.sh` |
| Windows CMD | `scripts\install-hooks.cmd` |
| Windows PowerShell | `.\scripts\install-hooks.ps1` |

팀원이 프로젝트를 클론했을 때도 **각자 한 번** 실행한다. 규칙·스킬은 커밋돼 있지만 git 훅 연결은 컴퓨터마다 따로다. Windows에서는 훅 설정 파일(`.cursor/hooks.json`·`.claude/settings.json`·`.agents/hooks.json`)에 그 컴퓨터의 Python 명령이나 경로가 들어갈 수 있으니, 그 변경은 커밋하지 않는다. 그대로 두면 `next-phase`와 `git stash`가 커밋하지 않은 변경으로 보고 멈추므로, 사람이 터미널에서 이 컴퓨터만의 변경으로 표시한다:

```bash
git update-index --skip-worktree .cursor/hooks.json .claude/settings.json .codex/hooks.json .agents/hooks.json
```

훅 설정을 실제로 고쳐 커밋할 때는 `--no-skip-worktree`로 먼저 되돌린다.

게이트 상태 확인:

| OS | 명령 |
|----|------|
| macOS / Linux / Git Bash | `./scripts/gate.sh status` |
| Windows CMD | `scripts\gate.cmd status` |
| Windows PowerShell | `.\scripts\gate.cmd status` |
| 공통 (Python) | `python scripts/_gate_cli.py status` |

`install-hooks`는 `.git/hooks/`에 커밋 잠금 훅을 설치하고(브랜치를 옮겨도 남는다. 원래 있던 훅은 `<이름>.user`로 옮겨 이어서 실행) Cursor 훅용 Python 명령(`python3` 또는 `python`)을 맞춘다.
다른 `core.hooksPath`·`.husky/`·`.pre-commit-config.yaml`이 있으면 멈춘다 (`--force`로 진행). 다른 저장소의 하위 폴더에서는 설치하지 않는다. `.cursor/hooks.json`·`.claude/settings.json`은 기존 내용에 우리 훅을 병합한다.

<!-- template-only:start -->
### 수동 복사

`guide.md`는 새 프로젝트에도 복사한다.

**macOS / Linux (rsync 있을 때)**

```bash
# 빈 새 폴더에만. 이미 파일이 있으면 덮어쓰므로 new-project 스크립트를 쓴다
rsync -a --exclude='.git' --exclude='.cursor/gate.json' --exclude='.cursor/handoff.md' \
  --exclude='.env' --exclude='.env.local' --exclude='.claude/settings.local.json' \
  --exclude='/.github' --exclude='/docs/decisions/0*' \
  --include='/.cursor/plans/_*.md' --exclude='/.cursor/plans/*.md' \
  --exclude='.cursor/mcp.json' --exclude='.codex/config.toml' --exclude='.gitignore.project-local' \
  --exclude='/scripts/_verify_phase_gate.py' --exclude='/scripts/new[-_]project*' \
  /path/to/default_ai/ /path/to/my-new-project/
cd /path/to/my-new-project
cp .project-skeleton/README.project.md README.md   # 제품 README 빈 양식 ({{PROJECT_NAME}}은 이름으로 바꾼다)
cp -R .project-skeleton/docs/. docs/               # 제품 docs 빈 양식
cp .gitignore.project .gitignore   # AI 규칙·스킬은 커밋, 게이트 상태·개인 설정은 제외
# AI 파일을 로컬에만 두려면: cat /path/to/default_ai/.gitignore.project-local >> .gitignore
mkdir -p .vscode && cp .vscode/settings.json.project .vscode/settings.json   # 탐색기 숨김
git init
./scripts/install-hooks.sh
./scripts/gate.sh status
```

**Windows (탐색기 또는 PowerShell)**

1. 템플릿 폴더 내용을 새 폴더에 복사한다.  
2. **제외:** `.git`·`.github` 폴더 · `.cursor/gate.json` · `.cursor/handoff.md` · `.cursor/plans/`의 `_`로 시작하지 않는 계획 · `docs/decisions/0*` · 개인 설정(`.claude/settings.local.json`, `.cursor/mcp.json`, `.codex/config.toml`) · `.gitignore.project-local` · `.env` · `scripts/_verify_phase_gate.py` · `scripts/new-project.*`·`new_project.py`  
3. 새 폴더에서 `.gitignore.project` → `.gitignore`, `.vscode/settings.json.project` → `.vscode/settings.json` 복사  
4. 새 폴더에서:

```powershell
Copy-Item .project-skeleton/README.project.md README.md
Copy-Item -Recurse -Force .project-skeleton/docs/* docs/
Copy-Item .gitignore.project .gitignore
New-Item -ItemType Directory -Force .vscode | Out-Null
Copy-Item .vscode/settings.json.project .vscode/settings.json
git init
.\scripts\install-hooks.ps1
.\scripts\gate.cmd status
```

이미 `.git`이 포함된 채로 복사했다면:

```bash
cd /path/to/my-new-project   # Windows: cd C:\path\to\my-new-project
rm -rf .git                  # Windows PowerShell: Remove-Item -Recurse -Force .git
git init
# 필요하면: git remote add origin <새-원격-URL>
./scripts/install-hooks.sh   # Windows: scripts\install-hooks.cmd
./scripts/gate.sh status     # Windows: scripts\gate.cmd status
```

<!-- template-only:end -->
- `enabled: false` → 작은 작업은 게이트 없이 진행 가능  
- **쓰는 도구로** 이 폴더를 연다 (Cursor Agent / Claude Code / Codex / Antigravity)  
- Large에서는 **채팅 선택**(버튼 또는 번호)으로 승인·단계 전진하는 것이 기본이다  
- **Windows에서 Cursor Agent**가 gate를 돌릴 때는 `./scripts/gate.sh` 대신 `python scripts/_gate_cli.py <명령>` 을 쓴다 (PowerShell/CMD).

스킬은 클론만 하면 붙는다 (스킬용 설치·링크 없음. 게이트 훅은 `install-hooks` 한 번).

| 도구 | 스킬 경로 |
|------|-----------|
| Cursor | `.cursor/skills/` |
| Claude Code | `.claude/skills/` |
| Codex, Antigravity | `.agents/skills/` |

쓰기 차단 훅: Cursor `.cursor/hooks.json`, Claude Code `.claude/settings.json`, Codex `.codex/hooks.json` (`/hooks`에서 신뢰), Antigravity `.agents/hooks.json`. `install-hooks`가 네 호스트 훅을 병합한다. git pre-commit은 도구와 관계없이 커밋을 잠근다.

### 선택 UI가 버튼으로 안 보일 때

결정 메뉴는 **구조화 질문 도구가 있으면** 클릭 카드, **없으면 한글 번호** `1` / `2` / `3` 이다. 가짜 버튼을 만들지 않는다.

- **Cursor:** 가능하면 `AskQuestion`. Grok·Auto가 Grok이면 번호로 나올 수 있다. 버튼을 쓰려면 Composer / Claude / GPT로 바꾼다.
- **Claude Code:** `AskUserQuestion`이 있으면 카드, 없으면 번호.
- **Codex · Antigravity:** 보통 번호 텍스트. `1` / `2` / `3`으로 고르면 게이트는 같다.

---

## 2. 역할

### 2-1. 사람 ↔ AI

| 사람 | AI |
|------|-----|
| 무엇을 만들지, 필수 기능 확정 | Plan 초안, 구현, 자동 테스트 |
| 설계(개발 언어 포함) / 전체 계획 / 상세 Plan / Review 뒤 확인을 **채팅에서 선택·승인** (버튼 또는 번호) · 커밋 | 선택에 맞춰 `./scripts/gate.sh` 대행. 나머지 단계는 바로 진행 |
| Guide대로 **직접** 테스트·검수 | User Test Guide · 리뷰 초안 |
| (선택) 터미널에서 동일 `gate.sh` 직접 실행 | `gate.json` **직접** 수정 · **선택 없는** 자가 승인 **금지** |

### 2-2. 시니어 역할 (한 채팅 · 전문 에이전트)

사람은 **채팅 하나**. 단계가 되면 **오케스트레이터**가 해당 전문 에이전트를 띄운다.  
역할 Skill(`senior-*`)은 Quality bar다. 기획·설계·디자인·개발·QA·보안 **본문은 그 에이전트**가 쓴다. 오케스트레이터가 Skill만 바꿔 본문을 쓰는 것은 실패다.  
**건너뛰기 금지:** 단계마다 해당 전문 에이전트 산출물이 있어야 한다. gate enabled 시 단계 순서를 건너뛰거나 Plan 승인 없이 코드를 쓰거나 사람 확인 없이 커밋하면 **차단**. UI Phase는 `approve-design-spec` 포함. 사람 확인 통과는 `approve-verify` → `allow-commit`.  
Marketplace에 봇을 여러 개 설치하는 구조는 아니다. spawn이 안 되면 Isolation Pass(`▶ 전문 에이전트 시작`)로 같은 흐름을 유지한다.  
AI 응답에 `역할: 시니어 ○○`이 붙는 것이 정상이다. 각 역할 Skill의 **Quality bar**를 충족해야 한다.

| Skill / 에이전트 | 한글 | 언제 주로 |
|------------------|------|-----------|
| `senior-architect` | 시니어 설계 | Explore, 구조·보안 |
| `senior-pm` | 시니어 기획 | 킥오프·Plan·**Explore/K2 설계 검수** |
| `senior-design` | 시니어 디자인 | **Plan(UI면 필수)** 시각 스펙 — 생략 불가 |
| `senior-dev` | 시니어 개발 | Implement |
| `senior-qa` | 시니어 QA | Verify·Review |
| `senior-security` | 시니어 보안 | Verify(코드 Phase)·마지막 Review |

에이전트 파일: `.cursor/agents/` · `.claude/agents/` · `.agents/agents/` · `.codex/agents/`

| 6단계 | 띄울 에이전트 |
|--------|----------------|
| Explore | 설계 → **기획(설계 검수)** |
| Document | 설계 또는 기획 |
| Plan | 기획 → (UI면) 디자인 |
| Implement | 개발 (디자인 스펙 준수) |
| Verify | QA ∥ (코드 Phase) 보안 병렬 (횟수: §0-3) |
| Review | QA → 설계 → (마지막 Phase) 보안 |

역할별 산출물: [`docs/ai/agent-workflow.md`](docs/ai/agent-workflow.md) 「역할 Skill」.  
Skill 목록: [`.cursor/skills/README.md`](.cursor/skills/README.md).

### 2-3. 역할 명시 호출 (Large / Medium / Small)

사용자가 채팅에서 역할을 **직접 지정**하면, 오케스트레이터는 **그 전문 에이전트만** 띄운다.  
지정하지 않으면 Large는 §2-2·`delivery-phase` Role map을 따른다.

예시:

```text
시니어 QA로만 리뷰해. 구현은 하지 마.
```

```text
시니어 디자인 관점으로 온보딩 화면 카피만 다듬어줘.
```

```text
시니어 설계로 이 변경의 영향 범위만 짧게 정리해. 코드 작성 금지.
```

```text
시니어 보안으로 이번 Phase diff만 점검해. 수정은 하지 마.
```

FAQ:

- **Q. 이 화면을 디자이너 에이전트가 했나?** → UI가 있는 Phase면 **Plan에서 디자인 에이전트**가 시각 스펙을 내고, **개발 에이전트**가 그걸 구현한 것이 정상이다. 오케스트레이터가 한 응답에서 기획+디자인+코드를 섞었으면 실패.  
- **Q. 기획은 기획 에이전트가 했나?** → 킥오프 K1·K4와 Delivery Plan에서 **기획 에이전트**가 본문을 쓴 것이 정상이다.  
- **Q. 역할을 안 쓰면?** → Large Phase면 단계 기본 에이전트. Small이면 보통 개발 중심으로 처리.  
- **Q. 여러 역할을 한 번에?** → 가능하면 하나만. 필요하면 “설계 후 QA”처럼 **순서**를 적는다.  
- **Q. Small인데 게이트는?** → 보통 `off`. 역할 지정과 게이트는 별개다.  
- **Q. 그림·설계 파일은 어디?** → 그림은 **선택 버튼(또는 번호 메뉴) 바로 위**, 그 답변 안에 그린 Mermaid. 새 창이 아닙니다. 파일은 에디터에서 AI가 적어 준 경로 (Cursor는 `Cmd+P`/`Ctrl+P`).  
- **Q. 질문을 한 번에 여러 개?** → K1은 한 번에 **2–3개까지**. AI가 나머지는 가정으로 채워 보여 주니 틀린 것만 고치면 된다. `추천대로`라고 해도 된다.  
- **Q. 개발 언어는 누가 정하나?** → **사람**. AI가 **K2 설계**에 추천 조합과 대안 조합(프론트+백엔드+DB+배포)을 이유와 함께 넣고, 설계를 승인할 때 함께 고른다. **조합은 프로젝트마다 다름**. AI가 알리지 않고 정하면 실패. 이미 있는 앱은 지금 언어를 그대로 쓴다 (§3-6).  
- **Q. 디자인을 건너뛰면?** → **UI Phase면 불가.** Plan에서 `senior-design` 시각 스펙 → 사람 승인 → `approve-design-spec` → implement. gate·훅이 코드 쓰기를 막는다. `.cursor/skills/` 없으면 규칙만 있고 **강제는 안 됨** — 템플릿 전체 복사 필수.

---

## 3. 새 프로젝트 (Large) — 권장 순서

바로 Phase Plan을 받지 않는다. **질문 → 전체 설계 합의 → docs → Phase Plan** 순이다.  
AI Skill: `project-kickoff` (자동 또는 명시).

### 3-0. 시작 — 무엇을 만들지 이렇게 적어 주세요

첫 메시지에 아래를 적으면 됩니다. **모르는 칸은 비워 두거나 “모르겠어, 제안해”** 라고 쓰면 됩니다.  
AI는 킥오프를 시작할 때 이 안내를 먼저 보여 준 뒤, 질문을 합니다.

```text
만들고 싶은 것: (누구를 위한 어떤 제품인지 한두 문장)
꼭 있어야 하는 기능:
-
지금은 안 해도 되는 것:
-
누가 쓰나: (역할·상황. 없으면 “모르겠어”)
잘 됐을 때 / 실패·빈 화면: (한 줄씩. 없으면 “모르겠어”)
화면: 웹 / 앱 / 둘 다 / 화면 없음 / 잘 모르겠음
로그인·저장할 데이터: (있으면) / 없음 / 모르겠음
알고 있는 제약: (기한 등. 없으면 생략)
```

언어(프론트·백엔드·DB)는 여기 적어도 되고, 비우면 **K2 설계**에서 AI가 추천하는 조합 중에 고릅니다.

이미 자유롭게 설명해 주셨으면 그걸 기준으로 이어갑니다. 양식을 다시 붙여 넣을 필요는 없습니다.

설계·기획이 나온 단계마다 채팅 **그 답변 안에** 한눈 그림이 있어야 합니다.  
질문만 하고 그림이 없으면 잘못된 것입니다. Mermaid가 안 그려져도 **글 흐름:** `A → B → C` 한 줄은 보여야 합니다.

| 단계 | 그림 |
|------|------|
| K1 질문·이해 | 지금까지 이해한 흐름 (사람 → 하는 일 → 결과). 미정은 “미정” 노드 |
| K2 전체 설계 | 저니 또는 시스템 (누가 → 무엇 → 어디) |
| K3 문서화 | K2와 **같은** 그림 |
| K4 전체 계획 + Phase 1 상세 | Phase 1→N |
| Explore | 이 Phase 이해·영향 |
| Document | 문서에 넣은 그림 (Explore와 같거나 변경분) |
| Plan | **이 Phase** 작업 순서 |

### 3-1. 질문 라운드 (K1)

새 Chat에서. 기능이 비어 있어도 된다. §3-0을 붙여도 되고, 아래처럼 킥오프만 요청해도 된다.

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
<!-- 스택, 플랫폼, 기한 등. 없으면 생략 -->
```

AI는 먼저 §3-0 시작 가이드를 보여 준 뒤, **이해한 내용과 가정**을 보여 주고 중요한 것만 한 번에 2–3개 묻는다. 틀린 가정만 고치고, 모르면 `추천대로`라고 하면 된다.  
답을 받은 다음 질문에 반영한다. 답이 흐리면 **같은 주제로 한 번 더** 묻는다. 6개를 한 번에 나열하지 않는다.  
질문은 넓은 한두 개가 아니라, 설계에 필요한 구멍을 메운다. 예: 누구용, 성공이 뭔지, 지금 vs 나중, 화면 흐름, 빈 화면·에러, 로그인·데이터, 안 하는 것.  
첫 설명에 이미 **구체적으로** 나온 §3-0 칸은 건너뛴다. 빈·흐린 칸만 묻는다. 첫 설명이 충분하면 질문 없이 이해 요약으로 갈 수 있다.
프론트·백엔드·DB 언어는 K1에서 묻지 않는다. **K2 설계**에서 추천·대안 조합으로 고른다.  
충분히 알면 이해 요약과 **한눈 그림**을 보여 주고 바로 설계 초안(K2)으로 이어간다. 잘못 이해한 부분은 K2 메뉴에서 고친다.

### 3-2. 전체 설계 합의 (K2)

채팅 **메시지 바로 위(이 답변 안)** 한눈 그림과, AI가 적어 준 **지금 볼 곳** 경로를 에디터에서 연다 (파일 트리 또는 Cursor `Cmd+P` / `Ctrl+P`).  
보통 `.cursor/plans/<이름>-design.md`. 그림은 선택 카드 위 답변 안에 있고, 별도 앱이 아니다.  
읽은 뒤 선택 UI: 추천 조합으로 합의 / 대안 조합으로 합의 / 설계 수정 / 보류. 다른 언어를 원하면 직접 적는다.

### 3-3. docs 문서화 (K3)

같은 그림(채팅 안)과 **지금 볼 곳**의 `docs/product.md`, `docs/architecture.md` 등을 에디터에서 연다.  
합의한 설계를 옮겨 적는 단계라 승인을 받지 않고 바로 K4로 간다. 고칠 점은 K4 메뉴에서 함께 말한다.

### 3-4. 전체 계획과 Phase 1 상세를 보고 채팅에서 선택 (K4)

한 번 승인하면 Phase 1 구현까지 이어진다. 다음 Phase는 그때 상세 계획을 따로 승인한다.

1. 채팅 안의 **Phase 한눈 그림**(1→N)과 **지금 볼 곳**의 Plan 파일(`.cursor/plans/<이름>.md`, `<이름>-phase1.md`, 화면이 있으면 화면 스펙)을 에디터에서 연다. 바쁘면 맨 위 `요약`만 읽어도 된다  
2. AI가 내는 **선택 UI**에서 고른다  
   - **버튼 카드**가 보이면 해당 항목을 클릭  
   - 텍스트 번호만 보이면 `1` / `2` / `3`  
   - 수정(`2`)이면 같은 메시지(또는 다음 메시지)에 고칠 내용을 적는다  

(터미널을 쓰고 싶다면 §4-3 동등 명령 참고.)

### 3-5. Phase마다 6단계 (Large)

**전체 그림:** §0 (Phase 6단계 · 보안 점검 횟수 · 에이전트). Small/Medium은 §0-1.

**Phase 개수**는 프로젝트마다 다르다 (Phase 1…N).  
**Large**에서 **각 Phase 안**의 아래 6단계를 건너뛰지 않는다.

| # | 단계 | 주 역할 | 채팅 예시 | 사람 할 일 |
|---|------|---------|-----------|------------|
| 1 | Explore | 설계 → **기획(설계 검수)** | `코드 작성하지 말고 이해해` | 없음 (보완 질문이 있으면 답) |
| 2 | Document | 설계/기획 | `이해한 내용을 문서화해` | 없음 (자동 진행) |
| 3 | Plan | 기획 → (UI면) 디자인 | `이 기능을 어떻게 구현할지 계획해` | **한눈 그림**+파일 확인 후 **메뉴에서 선택** |
| 4 | Implement | 개발 | `이 계획대로 구현해` | 실행 가능하면 **실행 가이드**로 켜 보기 |
| 5 | Verify | QA ∥ (코드) 보안 병렬 (횟수: §0-3) | `테스트·검증하고 보안도 점검해` | 없음 (자동 진행) |
| 6 | Review | QA+설계 → (마지막) 보안 | `다시 리뷰해` | 결과를 보고 **직접 확인 가이드**대로 써 본 뒤 **메뉴에서 선택** → 통과면 커밋 → “다음” |

채팅 순서: **QA ∥ 보안 점검 시작** → **보안 점검 완료·결과** → **Review 결과** → (마지막 Phase면 **실행 가이드** → **역할 기여**) → **직접 확인 가이드** → 메뉴.  
Review에서 고칠 것이 나오면 AI가 구현으로 돌아가 고치고 Verify·Review를 다시 한다 (최대 2회, 그래도 남으면 묻는다).

**보안 점검 횟수와 알림:** §0-3. 필요한 점검을 모두 통과하기 전에는 Review로 넘어가지 않고 확인 메뉴도 나오지 않는다.

승인 지점마다 AI는 선택 UI(가능하면 버튼)를 낸다. 사용자가 고르기 전에 그 지점을 넘거나 구현하지 않는다. 그 외 단계는 묻지 않고 이어간다.  
응답에 **지금 역할**(`역할: 시니어 ○○`)이 보여야 한다.

**gate enabled일 때 단계별 게이트 명령:**

| 단계 | 에이전트 | 승인 → gate |
|------|----------|------------------|
| Explore | 설계 → **기획(설계 검수)** | 자동 `advance document` |
| Document | 설계/기획 | 자동 `advance plan` |
| Plan | 기획 → (UI) 디자인 | **사람** `approve-plan-body` → (UI) `approve-design-spec` → `advance implement` |
| Implement | 개발 | 자동 `advance verify` |
| Verify | QA ∥ (코드) 보안 병렬 (횟수: §0-3) | 자동 `advance review` |
| Review | QA→설계 → (마지막) 보안 | **사람** 확인 → `approve-verify` → `allow-commit` → 사람이 커밋 → “다음” → `next-phase` (커밋 잠금 다시 걸림) |

Review부터는 코드 쓰기가 막힌다. 고치려면 `advance implement`(검증 승인·커밋 허용 초기화) → 수정 → Verify → Review 다시.

AI Skill: `delivery-phase` (+ 단계별 `senior-*`).

### 3-6. 개발 언어 고르기 (K2 설계와 함께)

파일 구조와 테스트가 언어에 따라 달라지므로 **계획보다 먼저**, K2 설계를 승인할 때 함께 고른다.

AI는 레이어를 따로 묻지 않고 **함께 쓸 수 있는 한 세트**를 추천과 대안으로 낸다. 조합은 프로젝트마다 다르다.

**예 — 웹 재고 관리:**

| | 추천: Next.js 한 벌 | 대안: React + Python |
|---|---|---|
| 프론트엔드 | Next.js (TypeScript) | React (TypeScript) |
| 백엔드 | Next.js에 포함 | FastAPI (Python) |
| DB | PostgreSQL | PostgreSQL |
| 이유 | 하나만 배포하면 됨 | 데이터 분석 기능을 붙이기 쉬움 |
| 단점 | 무거운 계산에는 약함 | 서버를 두 개 관리 |

- 메뉴에서 추천이나 대안을 고른다. 다른 언어를 원하면 직접 적는다.
- 첫 설명에 언어를 적었으면 그것을 쓰고 대안을 내지 않는다.
- `네 제안대로 해줘`면 추천 조합으로 정하고 다시 묻지 않는다 (설계 승인은 그대로 받는다).
- **간이 킥오프**는 계획에 추천 조합이 들어 있고, 계획을 승인하면 확정된다.
- **이미 있는 앱**은 지금 언어를 그대로 쓴다. 없던 DB를 붙이는 식으로 새 레이어가 필요할 때만 계획에서 고른다.
- 고른 값은 `docs/architecture.md`에 적힌다. AI가 알리지 않고 정하면 실패.

### 3-7. 실행 가이드 (개발이 끝난 뒤)

검수 시나리오와 별개다. **결과물을 어떻게 켜고 접속하는지**를 남긴다.

구현이 실행 가능한 산출물을 만들었으면 AI는 채팅과 `README.md` / `docs/development.md`에 실제 명령을 적는다 (추측 금지, secret 금지).

```
## 실행 가이드
- 준비: (런타임, 설치)
- 실행: (복사해 붙일 명령)
- 접속: (URL / 화면)
```

실행할 앱이 없는 Phase는 “이 Phase는 실행 대상 없음” 한 줄이면 된다.

### 3-8. 역할 기여 (개발이 끝난 뒤)

마지막 Phase에서 AI는 **어느 시니어 역할이 무엇을 만들었고, 그게 어디에 쓰이는지**를 채팅과 Phase Plan에 남긴다. 추측 금지. 안 쓴 역할은 “해당 없음”.

```
## 역할 기여
| 역할 | 만든 것 | 어떻게 쓰이는지 |
| 시니어 기획 | | |
| 시니어 설계 | | |
| 시니어 디자인 | | |
| 시니어 개발 | | |
| 시니어 QA | | |
| 시니어 보안 | | |
```

킥오프(질문·설계·docs·Phase Plan)도 한 줄씩 포함한다.

### 3-9. 이미 있는 앱의 큰 변경 (기존 앱 Large)

DB 스키마·로그인·아키텍처를 바꾸거나 여러 Phase가 필요한 작업이다. 새 제품이 아니므로 킥오프(K1–K4)를 하지 않는다.

```text
회원 테이블에 전화번호를 추가하고 가입 화면에서 받게 해줘.
```

1. AI가 관련 코드와 데이터를 조사한다 (영향 조사)
2. 설계와 계획을 **한 파일**로 보여 준다. 꼭 볼 것: **기존 기능 영향 · 이미 있는 데이터를 옮기는 방법 · 되돌리는 방법 · 회귀 테스트**
3. 한 번 승인하면 구현 → 검증 → 리뷰까지 이어진다
4. 직접 확인하고 커밋한다

Phase가 여러 개면 2번째부터는 상세 계획을 따로 승인한다. 운영 데이터에 migration을 실행하는 일은 사람이 직접 한다.

---

## 4. Phase Gate — 채팅 선택 (기본) / 터미널 (동등)

강제 검사의 진실 원천은 Plan Status가 아니라 **게이트 상태 파일**(`.git/phase-gate.json` 미러, 보기용 `.cursor/gate.json`)이다.  
승인 지점: **채팅에서 명시 선택 → AI가 `./scripts/gate.sh` 실행**. 자동 구간: 단계가 끝나면 AI가 바로 실행. 또는 사람이 같은 명령을 터미널에서 실행.

정확히는 `.git/phase-gate.json`(미러)이 원본이고 `.cursor/gate.json`은 보기용 사본이다(git 추적 안 함). 둘 다 `gate.sh`만 쓴다. 그래서 `git stash`·`checkout`·`reset`이나 `.cursor` 삭제로는 게이트가 꺼지지 않고, 미러가 깨지면 모두 잠긴 상태(fail-closed)가 되며 `gate.sh` 상태 변경 명령 하나로 복구된다. 게이트가 켜져 있으면 게이트 도구(`.githooks/`, `.git/hooks/`, `.git/config`와 `git config` 쓰기, `.cursor/hooks/`, `.cursor/hooks.json`, `.claude/settings.json`·`.claude/settings.local.json`, `~/.claude/settings.json`, `scripts/`의 게이트 도구) 수정도 막히므로, 도구를 고칠 때는 먼저 `gate.sh off`.

**게이트 on에서 막히는 것과 되는 것 (제품 작업 기준)**

- **코드로 보는 파일** (Plan 승인 전 쓰기 차단): `src/`·`app/`·`components/`·`pages/`·`api/`·`public/` 등 코드 폴더 전부와, 그 밖의 위치라도 코드 확장자(`.py` `.ts` `.html` `.css` `.sql` …)나 `package.json`·`Dockerfile` 같은 파일. `docs/`와 `.cursor/` 등 점(.) 폴더의 확장자는 보지 않는다.
- **`scripts/`**: 게이트 도구, `lib/`, `_`로 시작하는 이름, Python 표준 모듈과 같은 이름(`json.py`)은 막힌다. 그 외 제품 스크립트(`scripts/seed.py`, `scripts/db/…`)는 일반 코드처럼 Plan 승인 뒤 쓸 수 있다. 셸로 폴더에 복사(`cp x scripts/`)하면 이름을 몰라 막히니 파일 이름까지 쓴다. (Python 3.9 이하는 `scripts/` 전부 막힘)
- **`git stash`**: 게이트 도구(`scripts/lib/`, `.githooks/`, 훅 설정 등)에 커밋하지 않은 변경이 없으면 된다. `-a`/`--all`은 항상 막힌다. `git reset --hard`는 항상 막힌다.
- **정리 명령**: `find . -name '*.pyc' -delete`처럼 `-name` 뒤가 `*.pyc` `*.pyo` `*.log` `*.tmp` `*.swp` `*.bak` `*.orig` `*~` `.DS_Store` `Thumbs.db`이고 `-delete`가 맨 끝이면 된다.
- **되돌아가기**: `advance explore|document|plan`을 하면 상세 Plan·디자인 승인이 지워진다. 다시 승인해야 구현할 수 있다.

**포괄 차단 (게이트 on, 정밀 해석 없이 막음)**

- 쓰기 명령(`cp`·`mv`·`rm`·`tar`·`sed -i`·`>` 등)과 `$(…)`·백틱·`<(…)`이 한 명령에 있을 때. 예: `echo x > $(mktemp)`. 값을 먼저 확인한 뒤 따로 쓴다. 단, 읽기만 하는 것은 쓰기와 함께 있어도 된다: `T=$(mktemp -d)`와 그 안에 쓰기, `$(date)`, `$(cat f)`, `$(lsof -ti:3000)`, `$(curl -s …)`, `$((1+2))` 등.
- `find … -exec`·`xargs`·`parallel`이 쓰기 명령이나 셸을 실행할 때. `xargs grep` 같은 읽기는 된다.
- 저장소 루트로 폴더 내용을 복사하면서 다른 쓰기도 할 때, 루트에서 압축 해제할 때, `tar -P`·`--transform`, `rsync --files-from`·`-R` 등 대상 경로를 바꾸는 옵션.
- 위치를 모르는 경로(`cd "$X"`, `$D/…`)가 보호 파일 이름과 겹칠 때. PowerShell `-EncodedCommand`는 게이트 off여도 막는다.

**남은 위험 (best-effort)**: 훅은 셸 명령을 추정해서 판정하므로 같은 사용자 권한의 의도적 우회를 완전히 막지 못한다.

- 못 보는 것: 변수로 만든 코드 경로(`D=src; echo > $D/a.ts`), 목록에 없는 확장자·위치의 코드, 여러 명령에 나눈 바꿔치기, `git apply`·`patch`·`7z`가 쓰는 파일, 스크립트 파일이나 난독화한 코드를 거친 쓰기, PATH 앞의 가짜 `python3`.
- 게이트 off일 때: 위치를 모르는 `cd` 뒤의 게이트 파일 삭제, 루트에서의 압축 해제·`find . -delete`, `$(…)`로 만든 경로는 게이트 파일 보호 판정에서 빠진다.
- 훅은 7초 안에 답하지 못하면 차단한다. Codex·Antigravity는 훅을 시작하지 못해도 차단하도록 명령을 써 두었다. 단, Antigravity 앱이 시간 초과로 훅을 끊으면 통과된다.
- Claude Code: MCP 쓰기 도구(`mcp__*`)는 검사하지 않는다. `disableAllHooks`를 켜면 꺼진다(`install-hooks`가 경고). `install-hooks` 뒤 새 세션부터 적용된다.
- Cursor: 시간 초과와 정상 응답이 겹치면 JSON이 두 번 출력될 수 있다.

**마이그레이션 (다른 PC에서 `gate.json` 추적 해제 커밋을 pull할 때):**
- 그 PC의 `git status`에 `.cursor/gate.json`이 **M**(수정됨)이면 pull이 `would be overwritten by merge`로 실패한다. 순서: `cp .cursor/gate.json ~/gate.keep && git checkout -- .cursor/gate.json && git pull` → `cp ~/gate.keep .cursor/gate.json && ./scripts/install-hooks.sh` (그 상태로 미러가 만들어짐).
- **M이 아니면** pull이 로컬 `gate.json`을 지운다 → `./scripts/install-hooks.sh` 후 `./scripts/gate.sh status`로 확인하고, 쓰던 중이었다면 `gate.sh`로 다시 설정.

### 4-1. 선택 UI 우선순위 (Agent)

1. **구조화 질문 도구 사용 가능** (`AskQuestion` / `AskUserQuestion` 등) → 한글 옵션으로 **클릭 가능한 선택 카드** (한 메시지에 질문 하나)  
2. **불가** (Grok, Codex, Antigravity 등) → 아래와 같은 **한글 번호 텍스트 메뉴**로 대체  
3. 승인 지점에서는 선택 전에 게이트 전진·구현 금지. 선택 후 해당 `gate.sh`만 실행하고 `status`로 짧게 보고  

### 4-2. 메뉴 문구 (한글 · 버튼/번호 공통)

화살표(→) 줄은 선택 시 돌아가는 게이트 동작이다.  
버튼 라벨도 **같은 한글 문장**을 쓴다.

**① 킥오프 K2 — 전체 설계 초안 후**

채팅 안의 한눈 그림 + **지금 볼 곳**(에디터에서 `.cursor/plans/…-design.md` 열기).  
AskQuestion: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 <실제-경로> 를 연 뒤 어떻게 할까요?`

1. 추천 조합(<이름>)으로 설계를 합의하고, 문서 정리와 전체·1단계 계획까지 진행해 주세요  
   → `approve-design` → 문서화 → `kickoff phase_plan` → 전체 계획과 Phase 1 상세 초안  
2. 대안 조합(<이름>)으로 설계를 합의하고, 문서 정리와 전체·1단계 계획까지 진행해 주세요  
3. 설계 내용을 수정해 주세요 (문서화는 아직 하지 않음)  
4. 지금은 보류할게요  

K3 docs 문서화 뒤에는 메뉴가 없다. 바로 K4로 이어진다.

**② 킥오프 K4 — 전체 계획과 Phase 1 상세(Draft)를 받은 뒤**

1. 전체 계획과 1단계 상세 계획을 승인하고, 1단계를 만들어 주세요  
   → `approve-plan` → `advance document` → `advance plan` → `phase-ui true|false` → `approve-plan-body` → (UI면) `approve-design-spec` → `advance implement` → **`senior-dev`** (`on`과 묶지 않음)  
2. 계획 내용을 수정해 주세요 (지금은 승인하지 않음)  
3. 지금은 보류할게요. 나중에 이어갈게요  

Phase 2부터 Explore·Document 뒤에도 메뉴가 없다. PM 설계 검수가 `설계 충분`이면 Plan까지 이어지고, `보완 필요`면 질문 하나를 먼저 한다.

**③ Phase 2부터: 이 Phase의 상세 구현 계획(Plan)을 받은 뒤**

채팅 안의 **이 Phase 한눈 그림**과 **지금 볼 곳**의 Plan 파일을 에디터에서 연다.  
`역할: 시니어 기획` (+ UI면 `역할: 시니어 디자인` 시각 스펙)이 있어야 한다.  
AskQuestion: `바로 위 한눈 그림(이 답변에 그린 Mermaid)과, 에디터에서 <Plan 경로> 를 연 뒤 어떻게 할까요?`

1. 이 상세 계획을 승인하고, 이제 구현해 주세요  
   → `approve-plan-body`  
   → **UI Phase:** `approve-design-spec`  
   → `advance implement`  
   → **`senior-dev`**만  
   (기존 앱 Large는 이 승인 하나로 설계·전체 계획·Phase 1 계획을 함께 승인한다. §3-9)  
2. 상세 계획을 수정해 주세요 (구현은 아직 하지 않음)  
3. 지금은 보류할게요  

**④ 리뷰(Review)까지 끝난 뒤 — 사람 확인 (Phase에서 한 번)**

Verify 뒤에는 메뉴가 없다. QA·보안 점검을 통과하면 AI가 바로 Review까지 한다. (Small/Medium은 Review가 없으므로 Verify 뒤에 이 메뉴가 나온다.)

채팅에 Verify·Review 결과와 **보안 점검 결과**(`시니어 보안`, 마지막 Phase면 branch 전체)가 있어야 한다.
마지막 Phase면 **실행 가이드**(준비·실행·접속)와 **역할 기여**(누가 무엇을·어디에 쓰이는지)도 있어야 한다.
**직접 확인 가이드**(실행·확인·기대)대로 직접 해본다.
AskQuestion: `Phase <번호>을 직접 플레이해 보신 결과는 어떤가요?` (Small/Medium은 Phase가 없으므로 `직접 써 보신 결과는 어떤가요?`)
(화면이 없는 Phase는 `직접 확인해 보신 결과는 어떤가요?`)

채팅 메뉴에는 **커밋 항목이 없다.** `git commit`은 내가 직접 한다.

1. 직접 확인해 보니 통과예요. 이 Phase를 마무리해 주세요
   → `approve-verify` → `allow-commit` → 멈춤
2. 아직 문제 있어요. 같은 Phase에서 고쳐 주세요
   → `advance implement` (검증 승인·커밋 허용 초기화, 고친 뒤 Verify·Review를 다시 하고 이 메뉴로)
3. 지금은 보류할게요

**통과한 뒤:** 커밋하고 채팅에 `다음`이라고 쓴다 → `next-phase` → 다음 Phase의 상세 Plan까지 진행. 마지막 Phase는 커밋한 뒤 `끝`이라고 쓰면 게이트를 끄고 마친다 (켜 두면 다음 작은 수정이 막힌다).
`next-phase`는 커밋 잠금을 다시 건다. 그래서 커밋하지 않은 변경이 있으면 멈추고 목록을 보여 준다. 커밋 없이 가려면 그렇게 말한다.
**`.cursor/handoff.md`**도 갱신되므로 새 Chat으로 옮겨도 된다 (§0-5).

게이트가 켜져 있으면 `advance review`는 Verify 다음에만, `approve-verify`는 Review 뒤에만 된다.

### 4-3. 메뉴에서 수정할 때 (수정 선택 + 프롬프트)

별도 Chat을 새로 열 필요 없다.

- **버튼 UI**: “수정해 주세요”를 고른 뒤, 이어지는 메시지에 고칠 내용을 적는다  
- **번호 텍스트**: **`2`와 수정 내용을 같은 메시지에** 써도 된다  

```text
2
로그인에 소셜 로그인(Google)도 Phase 1에 넣어줘.
결제 관련은 Phase 3으로 미뤄줘.
```

```text
2
버튼 문구가 "저장"인데 "등록"으로 바꿔줘.
모바일에서 입력창이 가려지는 것도 같이 고쳐줘.
```

```text
2
Phase 2 Verify에서 로그인이 실패해.
에러 메시지: …
기대: 로그인 후 홈으로 이동
```

규칙:

- `2`만 보낸 뒤, 다음 메시지에 수정 내용을 이어서 써도 된다  
- 수정이 끝나면 AI가 **선택 UI를 다시** 낸다 (승인 / 추가 수정 / 보류 등)  
- 마음에 들 때만 승인·통과를 고른다  
- 수정 선택만으로는 승인·게이트 전진이 아니다  

### 4-4. 동등 터미널 명령 (선택)

채팅 선택 대신 직접 실행해도 결과는 같다.

| 상황 | 명령 |
|------|------|
| 현재 상태 | `./scripts/gate.sh status` |
| Large 시작·리셋 (Phase 1부터, 승인 초기화. AI가 실행) | `./scripts/gate.sh on` |
| 꺼 둔 프로젝트를 Phase 3부터 이어서 | `./scripts/gate.sh on 3` (승인은 다시 받는다) |
| 전체 설계 합의 | `./scripts/gate.sh approve-design` |
| Phase Plan 단계로 | `./scripts/gate.sh kickoff phase_plan` |
| 전체 Plan 승인 | `./scripts/gate.sh approve-plan` |
| 상세 Plan 승인 (step `plan`에서만) | `./scripts/gate.sh approve-plan-body` |
| 이 Phase에 UI 있음/없음 | `./scripts/gate.sh phase-ui true\|false` |
| 디자인 스펙 승인 (UI Phase · `phase-ui true` 후) | `./scripts/gate.sh approve-design-spec` |
| 사람 확인 통과 (Review 뒤, step `review`에서만) | `./scripts/gate.sh approve-verify` |
| 단계 설정 | `./scripts/gate.sh advance explore\|document\|plan\|implement\|verify\|review\|human_verify` |
| 커밋 잠금 해제 (채팅 메뉴에는 없음. 1번 통과 시 대행되거나 여기서 직접) | `./scripts/gate.sh allow-commit` |
| 커밋 다시 잠금 | `./scripts/gate.sh deny-commit` |
| 다음 Phase (커밋 후 · 커밋 잠금 다시 걸림) | `./scripts/gate.sh next-phase` (+ `.cursor/handoff.md`). 커밋하지 않은 변경이 있으면 멈춤, `--allow-dirty`로 진행 |
| handoff 재생성 | `./scripts/gate.sh handoff` |
| Deeplink 출력 | `./scripts/gate.sh handoff-url` |
| Small용 해제 | `./scripts/gate.sh off` |

게이트가 켜져 있으면 (`enabled: true`):

- Plan 미승인 또는 Implement 전 단계 → 코드 쓰기 차단 (폴더·확장자 기준은 위 § 4)  
- `allow_commit: false` → `git commit` 차단. 커밋을 만드는 git 명령(`merge`·`pull`·`cherry-pick`·`revert`·`rebase`·`am` 등)도 함께 차단 (`.githooks/pre-merge-commit`) (커밋을 만들지 않는 `--ff-only`·`--no-commit`·`--abort`는 허용)  
- Review부터 → 코드 쓰기 차단. 고치려면 `advance implement` 후 Verify·Review 다시  
- AI가 `gate.json`을 **직접** 쓰는 것 차단 (`gate.sh` 대행은 허용. 승인 지점은 사람 선택 후)

---

## 5. 작은 수정 (Small)

게이트는 끈 채로 (`off`) 일반적인 수정 요청만 하면 된다.

채팅에서 Small용 해제를 요청하거나:

```bash
./scripts/gate.sh off
```

예: `이 버그 고쳐줘`, `문구만 바꿔줘`.  
역할을 붙이려면 §2-3처럼 `시니어 개발로 …` / `시니어 QA로만 …`을 앞에 쓴다.  
개발 언어는 지금 앱의 것을 그대로 쓴다.

---

## 6. 중간 크기 (Medium)

Explore → 짧은 Plan → Implement → Verify.  
Verify는 `senior-qa` ∥ `senior-security` **병렬**, 보안 **1회** (보류거나 통과 뒤 코드가 바뀌면 재점검).  
사람 승인은 **Plan 1회 + 결과 확인 1회**.  
긴 Phase 분할·게이트는 필수가 아니다. 필요할 때만 `on` 한다.  
**작은 새 제품**(화면 1–2개, 최대 3단계, 서버·로그인·스키마·외부 연동 없음)도 이 크기다: K1 질문 → 설계+Plan 한 번에 승인 → 구현 → 결과 확인. “나눠서 만들자”고 하면 첫 단계만 만들고, 커밋한 뒤 `다음`이라고 하면 다음 단계를 기능 추가로 이어간다. 더 꼼꼼히 나누고 싶으면 `Large로 해줘`라고 하면 된다.  
단계마다 역할을 바꾸거나, §2-3처럼 한 역할만 명시해도 된다.  
개발 언어는 계획에 적힌 추천 조합을 계획과 함께 승인한다 (이미 있는 앱은 지금 언어 그대로).

---

## 7. 템플릿에 들어 있는 것

| 종류 | 위치 |
|------|------|
| Rules | `.cursor/rules/`, `AGENTS.md` |
| Skills | `.cursor/skills/` (`project-kickoff`, `delivery-phase`, `phase-gate` + `senior-*`) |
| Agents | `.cursor/agents/` (복제: `.claude/agents/`, `.agents/agents/`, `.codex/agents/`) |
| Hooks (Cursor) | `.cursor/hooks.json` |
| Hooks (Claude Code) | `.claude/settings.json` (PreToolUse 게이트 + SessionStart handoff) |
| Hooks (Codex · Antigravity) | `.codex/hooks.json` · `.agents/hooks.json` (PreToolUse 게이트 + SessionStart handoff) |
| Handoff (로컬) | `.cursor/handoff.md` (gitignore) |
| Plans | `.cursor/plans/_template.md` |
| Gate | `.cursor/gate.json`, `scripts/gate.sh` |
| Git hook | `.git/hooks/pre-commit` ← `install-hooks.sh`가 설치, `.githooks/pre-commit`을 이어서 실행 |
| 사람용 상세 | `docs/ai/agent-workflow.md` |

다른 프로젝트에 쓸 때: **이 레포를 복사**하면 Skills·Hooks·Rules가 함께 간다.

---

## 8. 하지 말 것

- “로그인/결제 전부 만들어줘”만으로 전 Phase 한 번에 구현 시키기  
- 질문·전체 설계 합의 없이 바로 Phase Plan  
- 승인 지점(설계·전체 계획과 Phase 1 상세·이후 상세 Plan·Review 뒤 사람 확인)을 **선택/승인 없이** 통과  
- 사용자 테스트 없이 다음 Phase로 넘어가기  
- AI에게 `gate.json`을 **직접** 고치게 하기  
- `.env` 실제 값을 채팅에 붙이기  

---

## 9. 한 줄 요약

**프로젝트 설명 → 질문 → 전체 설계 합의 → docs → 채팅 선택(버튼 또는 번호)으로 Phase Plan 승인 → Phase마다 6단계(오케스트레이터가 전문 에이전트를 띄움) → AI 검증 + 내가 테스트 → 선택으로 다음 진행.**  
수정이 필요하면 **수정 선택 + 고칠 내용**을 쓰면 된다. 버튼이 안 보이면 Cursor는 모델을 Composer/Claude/GPT로 바꾸거나, 모든 도구에서 번호 `1`/`2`/`3`으로 고른다.
