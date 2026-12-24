# Security

앱 인증·사용자 데이터는 없다. 프로토콜 레포 수준의 원칙만 둔다.

## Principles

- API key, password, token, secret을 스킬·docs·테스트·로그에 넣지 않는다.
- `.env` 실제 값을 읽거나 출력하지 않는다.
- Agent는 `.cursor/gate.json`을 직접 수정하지 않는다. 전진은 `./scripts/gate.sh`만. 승인 지점은 사람 선택 후에만 통과한다.

## Secrets

이 템플릿은 secret 저장소가 없다. 복사한 프로젝트에서 쓰는 값은 환경변수 또는 secret manager. 값은 이 문서에 적지 않는다.

## AuthN / AuthZ

해당 없음 (앱 로그인 없음). 게이트는 개발 절차 잠금이지 인증이 아니다.

## Threat Notes

- 스킬 파일이 세 경로에 복제된다. 내용에 secret을 넣으면 유출면이 세 배가 되므로 스킬에는 비밀을 두지 않는다.
- 전문 에이전트 정의(`.cursor/agents/` 등)에도 secret을 넣지 않는다. 오케스트레이터가 자식에게 넘기는 입력 패키지에 `.env` 실제 값을 넣지 않는다.
- 전문 에이전트도 `.cursor/gate.json`을 직접 수정하지 않는다. mutating `gate.sh`는 오케스트레이터만 (승인 지점은 사람 선택 후).
- 쓰기 차단 훅은 Cursor, Claude Code, Codex(`.codex/hooks.json`, `/hooks` 신뢰 필요), Antigravity(`.agents/hooks.json`)에 있다. git pre-commit은 도구와 관계없이 커밋을 잠근다. Codex `apply_patch` deny가 호스트 버그로 무시되는 환경에서는 pre-commit이 마지막 잠금이다. Antigravity는 훅이 실패하면 통과시키므로 훅 명령이 실패 시 직접 deny를 출력한다 (앱의 시간 초과는 막지 못함).

## Agent workflow

- **설계 (`senior-architect`):** K2/K3·Explore에서 threat model·auth/PII **설계** 수준
- **보안 (`senior-security`):** Verify에서 Phase diff, 마지막 Review에서 branch 전체를 본다. 일반 변경은 1회, 민감 변경(로그인·권한, 결제, 개인정보, secret, 파일 업로드 등)은 2회. 통과한 뒤 코드가 바뀌면 다시 본다. **필요한 점검이 모두 `통과`한 뒤에만** 사람 확인으로 간다. 기준과 생략 조건: `delivery-phase`의 `large.md` § Security review, 이유: `docs/decisions/004-lighter-rules.md`
- 점검·수정·재점검마다 **`## 보안 점검 시작`** / **`## 보안 수정 시작`** / **`## 보안 점검 완료`** (차수 표기). 침묵 금지
- Cursor에서는 `senior-security`가 필요 시 내장 `security-review` 서브에이전트를 보조로 쓸 수 있음. 사람에게 보이는 역할은 **시니어 보안**

## Reporting

해당 없음.
