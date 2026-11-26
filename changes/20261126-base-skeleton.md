# 2026-11-26 서버·클라이언트 베이스 파일

## 무엇을, 왜
- 팀원이 기능을 바로 나눠 구현할 수 있도록 서버·클라이언트 뼈대만 만들었습니다.
- 기능(이동, 전투, 상점 등)은 구현하지 않고 `TODO` 주석으로 위치만 표시했습니다.
- 동작하는 부분: 메시지 주고받기(길이+JSON), 접속·스레드·30Hz 게임 루프, ping/pong, 메시지 type별 처리 함수 연결, pygame 메인 루프·씬 전환·메인 메뉴 버튼.

## 바뀐 파일
- `common/protocol.py`
- `server/server.py`, `server/game.py`, `server/monsters.py`
- `client/main.py`, `client/network.py`, `client/scenes.py`, `client/renderer.py`, `client/ui.py`, `client/settings.py`
- `README.md`, `requirements.txt`, `.gitignore`

## 확인
- 서버를 띄우고 소켓으로 ping을 보내 pong을 받음, 모르는 type은 error 응답
- 클라이언트 파일 문법 검사 (py_compile)

## 남은 일
- 메시지 필드·에러 코드는 임시값 → 노션 명세와 맞추기
- 화면 크기 800x600은 front-end 브랜치 `화면UI.py`에 맞춘 값, 쿼터뷰/직각 2D 결정 후 `renderer.world_to_screen` 수정
