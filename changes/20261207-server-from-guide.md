# 2026-12-07 서버 폴더를 가이드 코드로 채우기

## 무엇을, 왜
- 베이스(뼈대)만 있던 서버를 노션 「PEW PEW 직접 만들기 가이드」의 완성 코드로 채웠습니다.
- 서버 코드가 `common`의 설정(config)·규약(protocol)·증강 뽑기·데이터(JSON)를 쓰기 때문에 `common`도 가이드 코드로 맞췄습니다.
- 클라이언트(`client/`)와 `run.py`는 건드리지 않았습니다. 가이드 protocol은 기존 메시지 이름을 모두 그대로 갖고 있어 지금 클라이언트 뼈대와 같이 돌아갑니다.

## 바뀐 파일
- 교체: `server/server.py`, `server/game.py`, `server/monsters.py`
- 추가: `server/battlefield.py`, `server/geom.py`
- 교체: `common/config.py`, `common/protocol.py`
- 추가: `common/augment_roll.py`, `common/data/augments.json`, `progression.json`, `shop.json`, `weapons.json`
- 추가: `tests/__init__.py`, `tests/test_game.py`, `tests/simulate.py`
- `README.md` (폴더 구조, 서버 확인 방법)

## 확인
- `python -m unittest tests.test_game` → 27개 OK
- `python -m tests.simulate 4` → 4명이 5웨이브 클리어 후 헬기 탈출 성공
- `python run.py` (서버 + 지금 클라이언트 뼈대) → 서버가 5555 포트로 켜지고 클라이언트도 오류 없이 실행
- `import client.main` 등 클라이언트 모듈 import OK

## 팀이 확인할 것
- 기존 `common/config.py`(#5 config정리)는 값이 비어 있어 실행이 안 되던 초안이라 가이드 config로 바꿨습니다. 초안과 다른 값:
  - 포트 1203 → 5555, 맵 120×70 → 40×26 (가이드의 돌 위치·거점 좌표가 40×26 기준), 결과 화면 10초 → 6초
  - 원하는 값이 있으면 `common/config.py`에서 바꾸면 됩니다 (맵 크기를 바꾸면 `STONE_NODES`, `BASE_X/Y`도 같이)
- `GAME_VERSION`이 0.1.0 → 1.1.0으로 바뀌었습니다 (서버·클라가 같은 protocol.py를 쓰므로 문제 없음).
- `release/PythonGame.exe`는 예전 코드로 만든 것이라 다시 빌드해야 새 서버가 들어갑니다.
- 클라이언트 화면(scenes, renderer 등)은 아직 뼈대입니다. 가이드의 client 코드로 채울지는 따로 정하기.
