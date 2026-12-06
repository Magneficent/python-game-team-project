# server·common 코드 스타일 정리 (2026-12-07)

## 무엇을, 왜
가이드에서 가져온 server·common 코드를 팀원(장대한)이 직접 쓴 코드 스타일에 맞춤.
참고한 코드: `config정리 (#5)` 커밋의 `common/config.py`, `game_test`의 config·geom, 수업 `lecture_07.py`.

| 스타일 | 바꾸기 전 | 바꾼 뒤 |
|---|---|---|
| 주석 붙여 쓰기 | `x = 1  # 설명` | `x = 1 #설명` |
| 칸막이 주석 | `# -----` / `# 시작` / `# -----` (3줄), `# ---- 갱신 ----` | `#시작`, `#갱신` (1줄) |
| docstring | `"""여러 줄 설명..."""` | `#첫 문장` 한 줄 주석 |
| 긴 주석 | 여러 줄 설명, `[완성본 추가]`·`[4주차]`·`[수정]` 표시 | 한 줄 요약, 표시 삭제 |
| 문자열 | `f"{p.name} 님"` | `"{} 님".format(p.name)` |

- 동작(코드 실행 내용)은 바꾸지 않음. 각 파일 맨 위에 스타일 정리 한 줄 주석을 넣음
- `protocol.py`의 state 형식 설명(목록 형태)은 자료 설명이라 여러 줄 그대로 둠
- docstring의 둘째 줄 이후 설명(실행 방법 등)은 지워짐 → 실행 방법은 README 참고

## 바뀐 파일
- server/battlefield.py, server/game.py, server/geom.py, server/monsters.py, server/server.py
- common/augment_roll.py, common/config.py, common/protocol.py

## 확인 결과
- `python -m unittest tests.test_game`: 27개 OK (바꾸기 전과 같음)
- `python -m tests.simulate`: 5웨이브 끝까지 진행, 헬기 탈출 성공

## 남은 일
- 팀원 확인 후 main 병합
- tests·client 폴더는 이번에 바꾸지 않음
