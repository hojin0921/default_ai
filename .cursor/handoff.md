# Chat handoff

> Phase 2 Human Verify 통과 후 `next-phase`. **새 Agent/Chat 세션**을 연 뒤 아래 **Start prompt**를 보내거나, 도구별 handoff(§0-5)를 따르세요.  
> **Cursor** · **Claude Code**: `sessionStart` / `SessionStart` 훅이 요약을 주입합니다. **Codex / Antigravity**: Start prompt 붙여넣기 + `AGENTS.md` 규칙.

_Updated: 2026-12-21T04:53:44Z_

## Gate snapshot

- Phase: **3**
- Step: **explore** (`Explore`)
- enabled: True
- plan_approved: True
- allow_commit: False

## Read first

- `.cursor/gate.json`
- `.cursor/plans/specialist-agents.md`
- `.cursor/handoff.md`
- `docs/product.md`
- `docs/architecture.md`

## Start prompt

```text
Phase 3 Explore부터 delivery-phase Skill대로 진행해줘.
- `.cursor/gate.json`과 Phase Plan·관련 docs만 읽어. 이전 채팅 기록은 없다고 가정.
- Explore→Document→Plan→Implement→Verify→Review 6단계·게이트·전문 에이전트 규칙을 지켜.
- Phase Plan: `.cursor/plans/specialist-agents.md`
```

## Deeplink (Cursor · 새 Chat · 프롬프트 미리 채움 · 전송 전 확인)

- Cursor: [cursor://anysphere.cursor-deeplink/prompt?text=Phase%203%20Explore%EB%B6%80%ED%84%B0%20delivery-phase%20Skill%EB%8C%80%EB%A1%9C%20%EC%A7%84%ED%96%89%ED%95%B4%EC%A4%98.%0A-%20%60.cursor%2Fgate.json%60%EA%B3%BC%20Phase%20Plan%C2%B7%EA%B4%80%EB%A0%A8%20docs%EB%A7%8C%20%EC%9D%BD%EC%96%B4.%20%EC%9D%B4%EC%A0%84%20%EC%B1%84%ED%8C%85%20%EA%B8%B0%EB%A1%9D%EC%9D%80%20%EC%97%86%EB%8B%A4%EA%B3%A0%20%EA%B0%80%EC%A0%95.%0A-%20Explore%E2%86%92Document%E2%86%92Plan%E2%86%92Implement%E2%86%92Verify%E2%86%92Review%206%EB%8B%A8%EA%B3%84%C2%B7%EA%B2%8C%EC%9D%B4%ED%8A%B8%C2%B7%EC%A0%84%EB%AC%B8%20%EC%97%90%EC%9D%B4%EC%A0%84%ED%8A%B8%20%EA%B7%9C%EC%B9%99%EC%9D%84%20%EC%A7%80%EC%BC%9C.%0A-%20Phase%20Plan%3A%20%60.cursor%2Fplans%2Fspecialist-agents.md%60](cursor://anysphere.cursor-deeplink/prompt?text=Phase%203%20Explore%EB%B6%80%ED%84%B0%20delivery-phase%20Skill%EB%8C%80%EB%A1%9C%20%EC%A7%84%ED%96%89%ED%95%B4%EC%A4%98.%0A-%20%60.cursor%2Fgate.json%60%EA%B3%BC%20Phase%20Plan%C2%B7%EA%B4%80%EB%A0%A8%20docs%EB%A7%8C%20%EC%9D%BD%EC%96%B4.%20%EC%9D%B4%EC%A0%84%20%EC%B1%84%ED%8C%85%20%EA%B8%B0%EB%A1%9D%EC%9D%80%20%EC%97%86%EB%8B%A4%EA%B3%A0%20%EA%B0%80%EC%A0%95.%0A-%20Explore%E2%86%92Document%E2%86%92Plan%E2%86%92Implement%E2%86%92Verify%E2%86%92Review%206%EB%8B%A8%EA%B3%84%C2%B7%EA%B2%8C%EC%9D%B4%ED%8A%B8%C2%B7%EC%A0%84%EB%AC%B8%20%EC%97%90%EC%9D%B4%EC%A0%84%ED%8A%B8%20%EA%B7%9C%EC%B9%99%EC%9D%84%20%EC%A7%80%EC%BC%9C.%0A-%20Phase%20Plan%3A%20%60.cursor%2Fplans%2Fspecialist-agents.md%60)
- Web: [https://cursor.com/link/prompt?text=Phase%203%20Explore%EB%B6%80%ED%84%B0%20delivery-phase%20Skill%EB%8C%80%EB%A1%9C%20%EC%A7%84%ED%96%89%ED%95%B4%EC%A4%98.%0A-%20%60.cursor%2Fgate.json%60%EA%B3%BC%20Phase%20Plan%C2%B7%EA%B4%80%EB%A0%A8%20docs%EB%A7%8C%20%EC%9D%BD%EC%96%B4.%20%EC%9D%B4%EC%A0%84%20%EC%B1%84%ED%8C%85%20%EA%B8%B0%EB%A1%9D%EC%9D%80%20%EC%97%86%EB%8B%A4%EA%B3%A0%20%EA%B0%80%EC%A0%95.%0A-%20Explore%E2%86%92Document%E2%86%92Plan%E2%86%92Implement%E2%86%92Verify%E2%86%92Review%206%EB%8B%A8%EA%B3%84%C2%B7%EA%B2%8C%EC%9D%B4%ED%8A%B8%C2%B7%EC%A0%84%EB%AC%B8%20%EC%97%90%EC%9D%B4%EC%A0%84%ED%8A%B8%20%EA%B7%9C%EC%B9%99%EC%9D%84%20%EC%A7%80%EC%BC%9C.%0A-%20Phase%20Plan%3A%20%60.cursor%2Fplans%2Fspecialist-agents.md%60](https://cursor.com/link/prompt?text=Phase%203%20Explore%EB%B6%80%ED%84%B0%20delivery-phase%20Skill%EB%8C%80%EB%A1%9C%20%EC%A7%84%ED%96%89%ED%95%B4%EC%A4%98.%0A-%20%60.cursor%2Fgate.json%60%EA%B3%BC%20Phase%20Plan%C2%B7%EA%B4%80%EB%A0%A8%20docs%EB%A7%8C%20%EC%9D%BD%EC%96%B4.%20%EC%9D%B4%EC%A0%84%20%EC%B1%84%ED%8C%85%20%EA%B8%B0%EB%A1%9D%EC%9D%80%20%EC%97%86%EB%8B%A4%EA%B3%A0%20%EA%B0%80%EC%A0%95.%0A-%20Explore%E2%86%92Document%E2%86%92Plan%E2%86%92Implement%E2%86%92Verify%E2%86%92Review%206%EB%8B%A8%EA%B3%84%C2%B7%EA%B2%8C%EC%9D%B4%ED%8A%B8%C2%B7%EC%A0%84%EB%AC%B8%20%EC%97%90%EC%9D%B4%EC%A0%84%ED%8A%B8%20%EA%B7%9C%EC%B9%99%EC%9D%84%20%EC%A7%80%EC%BC%9C.%0A-%20Phase%20Plan%3A%20%60.cursor%2Fplans%2Fspecialist-agents.md%60)

**Claude Code / Codex / Antigravity:** Deeplink 없음 → **Start prompt** 복사·붙여넣기. Claude Code는 `/clear` 또는 새 세션 시 `SessionStart` 훅이 요약 주입.

## Same-chat fallback

새 Chat 없이 이어갈 때는 위 Start prompt를 **현재 채팅**에 붙여넣어도 됩니다 (토큰은 계속 쌓입니다).
