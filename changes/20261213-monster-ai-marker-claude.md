# 2026-12-13 몬스터 코드 AI 표시를 ChatGPT → Claude로 바로잡음 (AI: Claude)

## 무엇을, 왜
- 몬스터 파트 담당자(박현우)는 ChatGPT를 쓴 적이 없고 Claude만 썼음 (사용자 확인)
- 2026-12-11에 팀원이 단 `#ai 시작` 표시를 일괄로 `#[AI: ChatGPT] 시작`으로 바꿨는데, 몬스터 코드에서는 이것이 잘못된 표시였음
- 몬스터 관련 71구간의 시작 표시를 `#[AI: ChatGPT] 시작` → `#[AI: Claude] 시작`으로 바꿈. 코드 내용, 끝 표시(`#[AI] 끝`), 줄 번호는 그대로임

| 파일 | 바꾼 구간 |
|---|---|
| solo/monsters.py | 13 (파일 안 전부) |
| solo/monster_draw.py | 35 (파일 안 전부) |
| solo/monster_sound.py | 8 (파일 안 전부) |
| solo/main.py | 5: 1334 `draw_battle_objects`, 1389 `draw_acid_cones`, 1505 `boss_frame_image`, 1648 `HUD.draw_boss`, 1669 `HUD.draw_round` |
| solo/config.py | 10: 218 무리 예고 원, 329 `MONSTER_SPEED_MUL`, 337·343·349·356 `MONSTERS`, 375 `IRON`·`NEST`·`ACID`·`SPLIT`, 414 `EFFECT_TIME`, 440·448 `MONSTER_SOUND` |

## 그대로 둔 것
- solo/main.py의 나머지 ChatGPT 101구간 (`HUD.draw` 전체와 `PreviewScene` 전체 등 몬스터 전용이 아닌 구간)
- solo/config.py 889 (엔딩 화면 시간), solo/logic.py 129·142 (대시, 탱커 생성)

## 확인 결과
- 바뀐 줄 수가 정확히 71줄 (파일별 13/35/8/5/10), 다른 줄은 바이트 단위로 같음
- 6개 파일 문법 검사 통과, AI 시작·끝 표시 짝 모두 맞음
- 몬스터 전용 3개 파일에 ChatGPT 표시 0개
