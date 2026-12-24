# Claude Code Instructions

공통 원칙: `AGENTS.md`. 사람용 협업 가이드: `docs/ai/agent-workflow.md`.
템플릿: `TEMPLATE.md`.

아래 줄이 공통 규칙 전체를 불러온다. 내용이 보이지 않으면 `AGENTS.md`를 먼저 읽는다.

@AGENTS.md

## Claude Code에서만

- Skills: `.claude/skills/`, 전문 에이전트: `.claude/agents/`. 승인과 질문은 `AskUserQuestion`으로 받고, 쓸 수 없으면 한글 번호로 받는다.
- 훅: `.claude/settings.json`의 `PreToolUse`가 게이트를 검사하고(`scripts/claude_hook.py`) `SessionStart`가 handoff 요약을 넣는다. 고친 훅은 새 세션부터 적용된다.
- Phase 경계의 새 세션(`/clear`)은 토큰 절약용 **권장**이다. 같은 채팅에서 이어가도 된다 (`guide.md` §0-5).
- 공통 규칙은 여기에 복사하지 않는다. 고칠 때는 `AGENTS.md`를 고친다.
