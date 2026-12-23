# Environment Variables

실제 secret 값은 이 문서에 **기록하지 않는다**. `.env.example`과 이름을 맞춘다.

이 템플릿 자체는 필수 환경변수가 없다. `.env.example`의 `DATABASE_URL` 등은 복사한 제품이 채울 자리다.

| Variable | Required | Description |
|----------|----------|-------------|
| (없음) | No | 템플릿 게이트·훅은 Python 3.8+ 와 Git만 필요하다 |

## Local Setup

템플릿만 쓸 때는 `.env`를 만들 필요가 없다. 제품 코드를 넣은 뒤 `.env.example`을 복사해 `.env`를 만들고 값은 로컬에만 둔다.

## Security

- `.env`는 커밋하지 않는다.
- AI/문서/로그에 실제 비밀값을 붙이지 않는다.
