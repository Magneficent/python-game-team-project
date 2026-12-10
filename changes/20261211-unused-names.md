# 2026-12-11 안 쓰는 변수·상수 삭제 (AI: Claude)

## 무엇을, 왜
- 코드 점검에서 찾은 안 쓰는 이름들을 사용자 요청으로 지움
- `solo/main.py` 상점 창(`ShopPanel`)의 그리기 함수: 지역 변수 `slot`, `spacing` 삭제
  - 칸 위치는 `slot_rect`가 계산해서 이 둘은 쓰이지 않았음
- `solo/main.py` 증강 창(`AugmentPanel`)의 그리기 함수: 지역 변수 `card`, `spacing` 삭제
  - 카드 위치는 `card_rect`가 계산해서 이 둘은 쓰이지 않았음
- `solo/logic.py`: 상수 `SHOTGUN_AMMO = 3`, `SHOTGUN_ANGLE = 15` 삭제
  - 샷건 퍼짐 각도는 `shotgun` 함수 안에 `(-10, 0, 10)`으로 직접 적혀 있어 쓰이지 않았음
- 같은 줄에 있던 `count`는 아래 반복문이 쓰므로 남김
- 지운 자리에 `#[AI: Claude]` 주석으로 지운 이유를 남김

## 그대로 둔 것
- `config.py`의 `UI_LAYOUT` 값(`slot`, `card`, `spacing`): 다른 곳(`slot_rect`, `card_rect` 등)이 씀

## 확인 결과
- `solo/*.py` 구문 검사 통과, pyflakes 경고 0개
- 화면 없이 실행한 시험: 상점 창과 증강 창을 열어 60프레임씩 그려 봄. 오류 없음
- 샷건 한 발이 그대로 3발로 나뉨
