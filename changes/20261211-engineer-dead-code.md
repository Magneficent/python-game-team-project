# 2026-12-11 건축가 안 쓰는 함수 2개 삭제 (AI: Claude)

## 무엇을, 왜
- 코드 점검에서 찾은 4·5번 문제를 사용자 요청으로 지움
- `solo/logic.py`의 `Engineer.skill_engineer` 삭제
  - E키를 안 눌렀는데 재료가 1개 이상이면, 만들지 않은 `wall` 변수를 써서 `UnboundLocalError`가 남
  - 만든 벽을 게임(`game.walls`)에 넣지도 않아서 눌러도 벽이 생기지 않음
- `solo/logic.py`의 `Engineer.take_materials` 삭제
  - `return player["materials"] and False`처럼 반환값이 뜻 없이 섞여 있음
- 둘 다 `main.py`를 포함해 아무 데서도 부르지 않았음. 지금 벽 짓기는 G키 `build_wall`, 재료(돌)는 `values["stones"]`가 맡음
- 지운 자리에 `#[AI: Claude]` 주석으로 지운 이유를 남김

## 그대로 둔 것
- `Engineer.create_wall`, `wall_damage`, `create_material`, 상수 `MATERIALS`·`WALL_WIDTH`·`WALL_HEIGHT`·`WALL_HP`: 지금은 아무 데서도 부르지 않지만, 이번 요청 범위가 아니어서 남김

## 확인 결과
- `logic.py` 구문 검사, pyflakes 통과
- 두 함수 이름이 `solo/*.py` 어디에도 남아 있지 않음 (주석 제외)
- 화면 없이 실행한 시험: 건축가로 스테이지 1~5를 각각 400초씩 돌림(E·Q·C·G·F 키 포함). 오류 없음
