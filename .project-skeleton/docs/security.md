# Security

<!-- 설계(K2/K3)에서 정한 보안 모델만 적는다. 실제 secret 값은 적지 않는다. -->

## Principles

- API key, password, token, secret을 코드·docs·테스트·로그에 넣지 않는다.
- `.env` 실제 값을 읽거나 출력하지 않는다.

## Secrets

<!-- TODO: secret을 어디에 두는지 (환경변수, secret manager). 값 금지 -->

## AuthN / AuthZ

<!-- TODO: 로그인 방식, 권한 모델. 없으면 "해당 없음" -->

## Sensitive Data

<!-- TODO: 개인정보·민감 데이터와 저장·전송 방식 -->

## Threat Notes

<!-- TODO: 주요 위협과 대응 -->
