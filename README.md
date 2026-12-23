# AI Project Template

AI와 같이 개발하기 위한 **프로토콜 템플릿**이다. 앱 서버는 없다. Cursor, Claude Code, Codex, Antigravity에서 같은 킥오프·Phase 단계·게이트로 일한다.

사용법: [`guide.md`](guide.md) · 구조: [`TEMPLATE.md`](TEMPLATE.md) · 사람용 흐름: [`docs/ai/agent-workflow.md`](docs/ai/agent-workflow.md)

## Overview

사람은 채팅 하나에서 목표·승인·직접 테스트를 한다. 일상 작업 기본은 Small/Medium이다. Large일 때 단계가 되면 오케스트레이터가 기획·설계·디자인·개발·QA·보안 전문 에이전트를 띄운다. Large 강제 검사의 원본은 `.git/phase-gate.json` 미러이고, `.cursor/gate.json`은 보기용 사본이다.

## Setup

Python 3.8+ 와 Git이 필요하다.

```bash
./scripts/install-hooks.sh
./scripts/gate.sh status
```

Windows: `scripts\install-hooks.cmd` 후 `scripts\gate.cmd status`.  
새 제품 폴더: `python3 scripts/new_project.py <대상폴더>`.

상세: [`docs/development.md`](docs/development.md)

## Development

클론 후 `install-hooks` 한 번. 게이트 상태는 `./scripts/gate.sh status`로 본다. Agent는 `gate.json`과 미러를 직접 수정하지 않는다.

## Testing

```bash
python3 scripts/_verify_phase_gate.py
```

Windows: `python scripts/_verify_phase_gate.py`. 상세: [`docs/testing.md`](docs/testing.md)

## Deployment

앱 배포 없음. GitHub Actions(`.github/workflows/verify.yml`)가 위 검증을 실행한다. 상세: [`docs/deployment.md`](docs/deployment.md)
