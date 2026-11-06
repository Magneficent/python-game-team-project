# 🎮 Python 게임 팀 프로젝트

5명이 함께 만드는 **Python 서버–클라이언트 게임**입니다.

| 항목 | 내용 |
|---|---|
| 게임 이름 (가제) | ___ |
| 장르 | ___ |
| 구조 | 서버 1개 + 클라이언트 여러 개 (TCP 소켓, JSON 한 줄 = 메시지 하나) |
| 게임 라이브러리 | ___ (후보: pygame, arcade, pyxel) |
| 팀 | 🖥️ 서버 2명 / 🎮 클라이언트 3명 |

---

## 처음 시작하기

```bash
# 1) 내려받기 (OneDrive 같은 동기화 폴더 말고, 영어 경로 추천)
git clone https://github.com/Magneficent/python-game-team-project.git
cd python-game-team-project

# 2) 라이브러리 설치 (requirements.txt 에 적힌 것)
pip install -r requirements.txt

# 3) VS Code 로 열기
code .
```

VS Code를 열면 추천 확장 설치 알림이 뜹니다: **Python, Pylance, Black Formatter** → 설치하세요.
(저장할 때 자동 정렬이 켜져 있어 공백 때문에 생기는 충돌이 줄어듭니다.)

## 실행하기

항상 **프로젝트 맨 위 폴더**에서 실행합니다. VS Code 터미널(`Ctrl + ``)을 2개 이상 엽니다.

```bash
# 터미널 1: 서버 먼저
python -m server.main

# 터미널 2, 3 ...: 클라이언트 (여러 개 띄우면 멀티 테스트)
python -m client.main
```

> `python client/main.py` 처럼 실행하면 `common` 을 찾지 못해 오류가 납니다. 꼭 `python -m` 형식으로 실행하세요.

## 폴더 구조와 담당

```
python-game-team-project/
├─ server/        🖥️ 서버팀만 수정
│  ├─ main.py         서버 실행 시작점
│  ├─ network.py      접속 받기, 메시지 송수신
│  ├─ game_state.py   플레이어·적 위치, 점수 등 게임 상태
│  └─ logic.py        이동·충돌·점수 판정, 적 AI
├─ client/        🎮 클라이언트팀만 수정
│  ├─ main.py         클라이언트 실행 시작점, 게임 루프
│  ├─ network.py      서버 접속, 입력 보내기·상태 받기
│  ├─ renderer.py     화면 그리기
│  ├─ ui.py           메뉴, HUD
│  └─ assets/         이미지(images/), 효과음(sounds/)
├─ common/        🤝 공용 (바꾸려면 두 팀 모두 승인)
│  ├─ protocol.py     메시지 종류·형식
│  └─ settings.py     포트, 화면 크기, FPS 등
├─ docs/          문서 (GitHub 입문 가이드)
└─ .vscode/       팀 공통 VS Code 설정
```

## 통신 규약 (요약)

| 방향 | type | 예시 |
|---|---|---|
| 클라 → 서버 | `join` | `{"type": "join", "name": "철수"}` |
| 서버 → 클라 | `welcome` | `{"type": "welcome", "player_id": 1}` |
| 클라 → 서버 | `input` | `{"type": "input", "keys": ["left", "jump"]}` |
| 서버 → 클라 | `state` | `{"type": "state", "players": [...], "enemies": [...], "score": 120}` |
| 서버 → 클라 | `game_over` | `{"type": "game_over", "winner": 1}` |
| 클라 → 서버 | `leave` | `{"type": "leave"}` |

**판정은 서버가 합니다.** 클라이언트는 입력만 보내고, 서버가 보낸 상태를 그립니다.

## 협업 규칙

자세한 내용은 [CONTRIBUTING.md](CONTRIBUTING.md), Git 사용법은 [docs/GitHub_입문_가이드.md](docs/GitHub_입문_가이드.md)를 보세요.

1. `main`에 직접 push 금지 → 브랜치 → Pull Request → 리뷰 1명 승인 → merge
2. 브랜치 이름: `feature/server-…`, `feature/client-…`, `fix/…`, `docs/…`
3. 작업 시작 전 `git switch main` → `git pull`, 하루 작업이 끝나면 push
4. 서버팀은 `server/`, 클라이언트팀은 `client/`만 수정
5. `common/`을 바꾸는 PR은 서버·클라이언트 각 1명씩 승인
