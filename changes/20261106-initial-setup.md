# 2026-11-06 프로젝트 초기 세팅

## 무엇을, 왜

GitHub를 처음 쓰는 5인 팀이 바로 협업을 시작할 수 있도록 저장소 뼈대를 만들었습니다.
노션 팀 페이지에서 정한 내용(서버 2명/클라이언트 3명, 서버–클라이언트 구조, VS Code, Git 명령어 사용)을 따릅니다.

- 폴더를 `server/`(서버팀), `client/`(클라이언트팀), `common/`(공용)으로 나눠 서로 다른 파일을 고치게 함 → 충돌 감소
- `common/protocol.py`에 통신 규약(join, welcome, input, state, game_over, leave)과 JSON 한 줄 인코딩 함수
- 1주차 목표("클라이언트가 서버에 접속해 메시지 한 줄 주고받기")까지 동작하는 최소 코드
  - 서버: 접속 받기, join → welcome 응답, 연결 끊기면 플레이어 삭제, Windows에서도 Ctrl + C로 종료되게 처리
  - 클라이언트: 서버 접속, join 보내고 player_id 받기
  - 나머지(입력 처리, 판정, 화면 그리기)는 `TODO(서버팀)`, `TODO(클라이언트팀)` 주석으로 자리만 만들어 둠
- 협업 문서: README(실행법·구조·규약 요약), CONTRIBUTING(브랜치·커밋·PR 규칙), PR 템플릿, GitHub 입문 가이드(맨 위 폴더)
- 팀 공통 설정: `.vscode/`(Black 저장 시 자동 정렬, 추천 확장), `.gitattributes`(줄바꿈 LF 통일, 이미지·사운드 바이너리 처리)

## 바뀐 파일

- `README.md` (GitHub 자동 생성본을 교체)
- `CONTRIBUTING.md`, `.gitattributes`, `requirements.txt`
- `.github/pull_request_template.md`
- `.vscode/settings.json`, `.vscode/extensions.json`
- `common/__init__.py`, `common/protocol.py`, `common/settings.py`
- `server/__init__.py`, `server/main.py`, `server/network.py`, `server/game_state.py`, `server/logic.py`
- `client/__init__.py`, `client/main.py`, `client/network.py`, `client/renderer.py`, `client/ui.py`
- `client/assets/images/.gitkeep`, `client/assets/sounds/.gitkeep`
- `GitHub_입문_가이드.md` (README 옆 맨 위 폴더)
- `changes/20261106-initial-setup.md` (이 파일)

## 확인 결과

- `python -m server.main` 실행 후 `python -m client.main` 을 2번 실행 → 각각 player_id 1, 2를 받고 서버 로그에 입장·종료가 찍히는 것 확인
- 외부 라이브러리 없이 Python 표준 라이브러리만 사용

## 남은 일 / 팀이 할 일

- 게임 이름·장르·게임 라이브러리(pygame 등) 정하기 → `requirements.txt`에 추가
- 팀장: Settings → Collaborators 에서 팀원 4명 초대
- main 브랜치 보호 규칙: 무료 계정의 비공개 저장소에서는 설정이 안 될 수 있음 → 팀 규칙으로 지키기
- 이 브랜치를 PR로 만들어 main에 merge
