# Deployment

앱 런타임·스테이징 서버는 없다. 이 템플릿의 “배포”는 저장소 검증이다.

## Environments

- local: 개발자 머신에서 `install-hooks` 후 작업
- CI: GitHub Actions `verify` 워크플로

## Pipeline

`.github/workflows/verify.yml`이 push / pull_request 때 다음을 실행한다.

1. `python3 scripts/install_hooks.py`
2. `python3 scripts/_verify_phase_gate.py`

실패하면 머지 전에 고친다.

## Release

템플릿 변경은 git에 커밋한다. `new-project`로 복사한 제품 레포의 배포는 그 제품 `docs/deployment.md`에 적는다.

## Health Checks

`python3 scripts/_verify_phase_gate.py`가 `ALL PASSED`이면 템플릿 검증 통과.
