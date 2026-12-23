# Project skeleton

`scripts/new_project.py`가 새 프로젝트를 만들 때 `docs/`에 덮어 넣는 **빈 양식**.
템플릿 레포 자신의 `docs/`(이 템플릿을 설명하는 내용)는 새 프로젝트로 가지 않는다.

- 여기 있는 파일 = 새 프로젝트에서 그 경로의 시작 내용
- 여기 없는 `docs/` 파일(`ai/`)은 템플릿 것을 그대로 복사
- `README.project.md` = 새 프로젝트의 `README.md` (`{{PROJECT_NAME}}`은 폴더 이름)
- `docs/decisions/NNN-*.md`(템플릿의 ADR)는 복사하지 않는다
