# Architecture Decisions

현재 구조는 `docs/architecture.md`, **왜 그렇게 했는지**는 여기 ADR에 둔다.

## Naming

`NNN-short-title.md` (예: `001-use-postgresql.md`)

## Template

```md
# ADR-NNN: Title

## Status

Proposed | Accepted | Superseded

## Context

왜 결정이 필요했는가.

## Decision

무엇을 선택했는가.

## Alternatives

고려했지만 선택하지 않은 옵션.

## Consequences

이점·제약·후속 작업.
```

| ADR | 제목 | 상태 |
|-----|------|------|
| [001](001-kickoff-design-first.md) | 킥오프는 질문 → 전체 설계 합의 → docs → Phase Plan | Accepted (phase 번호 유지는 002로 대체) |
| [002](002-review-before-human-check.md) | Review 뒤 사람 확인 1회 · Stack은 설계와 함께 · 기존 앱 Large | Accepted |
| [003](003-commit-ai-rules.md) | 새 프로젝트는 AI 규칙·스킬·계획을 커밋 | Accepted |
| [004](004-lighter-rules.md) | 규칙 원본은 하나 · 보안 점검은 위험에 맞게 · K1은 가정 먼저 | Accepted |
| [005](005-short-plans.md) | 나눠 만드는 작은 제품도 간이 킥오프 · 계획 문서 상한 | Accepted |
| [006](006-large-first-approval.md) | 새 제품 Large의 계획 승인 합치기 · 임시 폴더 작업 허용 | Accepted |

추측으로 ADR을 대량 생성하지 않는다.
