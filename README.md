# Python Game Team Project

pygame 클라이언트 + 파이썬 소켓 서버로 만드는 멀티플레이 게임입니다.
지금은 **베이스(뼈대) 파일**만 있고, 기능은 `TODO` 주석 위치에 직접 구현합니다.

## 실행

```bash
pip install -r requirements.txt   # pygame 설치 (클라이언트만 필요)

python -m server.server   # 서버 (저장소 맨 위 폴더에서)
python -m client.main     # 클라이언트 (다른 터미널에서)
```

`python server/server.py`처럼 파일 경로로 실행하면 `common`을 못 찾으니 꼭 `-m`으로 실행하세요.

### 하나로 실행 (run.py / exe)

```bash
python run.py            # 서버 + 클라이언트 같이 (방 만드는 사람)
python run.py --client   # 클라이언트만 (다른 사람 방에 접속)
python run.py --server   # 서버만
```

- 파이썬 없이 실행: `release/PythonGame.exe` (위와 같은 옵션 사용, 더블클릭하면 서버 + 클라이언트)
- exe 다시 만들기 (코드 수정 후):
  ```bash
  pip install pyinstaller
  python -m PyInstaller --noconfirm --onefile --console --name PythonGame --paths . --hidden-import server.server --hidden-import client.main --add-data "client/assets;client/assets" --distpath release run.py
  ```
  생기는 `build/`, `PythonGame.spec`은 올리지 않습니다 (.gitignore).

## 폴더 구조

```
run.py          서버·클라 한 번에 실행 (exe 시작 파일)
release/        PythonGame.exe
common/
  protocol.py   서버·클라 공용 규약: 포트, 메시지 type, 에러 코드, send_msg/recv_msg
server/         (pygame 없이 표준 라이브러리만)
  server.py     네트워크: 접속 받기, 메시지 받기 -> handle() -> game, 30Hz 게임 루프
  game.py       게임 규칙: Player, Game, 단계(lobby/prepare/battle/shop), on_*() 처리 함수
  monsters.py   몬스터 AI, 흐름장 길찾기
client/
  main.py       App: pygame 창, 메인 루프, 씬 전환
  network.py    서버 연결, 받기 스레드 + 큐
  scenes.py     화면별 클래스 (메인 메뉴, 로비, 게임, 상점)
  renderer.py   월드 좌표 -> 화면 좌표, 월드·HUD 그리기
  ui.py         버튼, 글자 출력
  settings.py   화면 크기, FPS, 색
  assets/       이미지, 사운드
```

## 원칙

- 위치·충돌·데미지·골드 등 **결과는 서버가 정하고**, 클라이언트는 입력을 보내고 그리기만 합니다.
- 메시지 = 4바이트 길이 + JSON. 모든 메시지는 `{"type": ..., ...}` 형태입니다.
- `common/protocol.py`를 바꿀 때는 서버 담당 1명 + 클라 담당 1명이 확인합니다.

## 새 메시지 추가 순서

1. 노션 메시지 명세에 추가
2. `common/protocol.py`에 상수 추가
3. `server/game.py`에 `on_xxx()` 처리 메서드 (거절은 `raise GameError(코드)`)
4. `server/server.py`의 `self.handlers` 표에 한 줄 연결
5. 클라이언트: 보낼 곳에서 `self.app.net.send(...)`, 받을 씬의 `on_message()`에서 처리
