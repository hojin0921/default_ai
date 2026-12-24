# ADR-003: 새 프로젝트는 AI 규칙·스킬·계획을 커밋한다

## Status

Accepted (2026-12-24)

## Context

새 프로젝트의 `.gitignore`가 AI 파일 전체를 제외했다. 다른 컴퓨터나 팀원의 클론에는 규칙·스킬이 없었고, 승인한 계획과 프로젝트에서 배운 점도 이력에 남지 않았다.

## Decision

- 기본은 `.cursor/`·`.claude/`·`.agents/`·`.codex/`·`AGENTS.md`·`CLAUDE.md`·게이트 스크립트를 커밋한다.
- 제외: `.cursor/gate.json`, `.cursor/handoff.md`, 개인 설정(`settings.local.json`, MCP 설정 등), `.env`, 백업 폴더.
- 예전 방식은 `new-project --local-only`로 고를 수 있다. 이미 있는 `.gitignore`의 줄은 지우지 않는다.
- 게이트 상태는 컴퓨터마다 따로다. 원본이 `.git/` 안에 있기 때문이다.

## Alternatives

- 지금처럼 전부 로컬에 두기: 혼자 쓰는 한 컴퓨터에서는 충분하지만 클론에 규칙이 없다. `--local-only`로 남겼다.
- 스킬만 커밋하기: 훅과 게이트 스크립트가 없어 클론에서 규칙을 강제할 수 없다.

## Consequences

- 클론한 사람은 `install-hooks`를 한 번 실행해야 게이트가 동작한다.
- git 훅은 작업 폴더가 아니라 `.git/hooks/`에 설치한다. 게이트 파일이 없는 브랜치로 옮겨도 커밋 잠금이 남아야 하기 때문이다. 훅은 게이트 원본(`.git/phase-gate.json`)을 직접 읽고, 원래 있던 훅은 `<이름>.user`로 옮겨 이어서 실행한다.
- 훅과 스크립트를 바꾸는 PR은 팀원 컴퓨터에서 실행될 코드를 바꾼다. `scripts/`·`.githooks/`·`.cursor/hooks*`·`.claude/settings.json` 변경은 꼭 검토한다.
- 게이트 파일이 git에 들어가므로 `git stash`는 그 파일에 커밋하지 않은 변경이 있을 때만 막는다.
- 공개 저장소라면 계획·규칙도 공개된다. 원하지 않으면 `--local-only`를 쓴다.
