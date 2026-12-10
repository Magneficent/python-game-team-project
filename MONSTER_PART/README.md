# 몬스터 파트 (MONSTER_PART)

팀 게임에 몬스터·웨이브·보스·몬스터 그리기·몬스터 효과음을 붙이기 위한 폴더입니다.
SOLO_MERGED(UI 솔로 + 몬스터)에서 몬스터와 관련된 것만 떼어 냈습니다.

- 좌표·거리: 모두 **타일 단위** (UI와 같음, 1타일 = `TILE_SIZE` px)
- 시험: 이 폴더에서 `python -m unittest test_monsters` (32개)

## 1. 파일

| 파일 | 내용 | 팀 게임에 복사 |
|---|---|---|
| `monsters.py` | 일반 몬스터 6종, 철갑 파쇄자, 독성 둥지, 근접 공격 모션 | O |
| `monster_game.py` | 팀 `Game`이 상속하는 `MonsterGame` (웨이브, 등장, 보스 체력바, 몸 충돌, 총알 판정) | O |
| `monster_config.py` | 몬스터·웨이브·공격·몸 충돌·소리 설정값 | O |
| `monster_draw.py` | 몬스터·효과·예고·웨이브 안내 그리기 | O |
| `monster_sound.py` | 몬스터 효과음 | O |
| `resources.py` | 몬스터 스프라이트 불러오기 | O |
| `assets/images/monsters/zombies/` | 몬스터 그림 | O |
| `assets/sounds/sfx/monster/` | 몬스터 소리 (README.txt에 소리 규칙) | O |
| `config.py` | 시험용 설정 (팀 config 대신) | X |
| `example_game.py` | 연결 예시 겸 시험용 게임 | X (참고용) |
| `test_monsters.py` | 몬스터 시험 | 선택 |

## 2. 설정 (config.py)

팀 `config.py` **맨 아래**에 한 줄:

```python
from monster_config import *
```

팀 `config.py`에 이미 있어야 하는 이름 (UI 설정에 다 있음):

| 이름 | 쓰는 곳 |
|---|---|
| `TILE`, `MAP_W`, `MAP_H`, `SCREEN_SIZE` | 좌표 변환, 맵 끝 판정 |
| `BASE_CENTER`, `BASE_W`, `BASE_H` | 거점 위치·크기 |
| `DRAW_ROWS` | 스프라이트 방향별 줄 (`down/up/left/right`) |
| `ASSETS`, `UI_IMAGES` | 그림·소리 폴더 |
| `PHASE_SHOP` | 쉬는 시간 단계 이름 |

`monster_config.py`가 새로 만드는 값 중 팀 값과 겹칠 수 있는 것: `CORE_HALF`, `WALL_RADIUS`, `PHASE_WAVE`.
팀 구조물 크기가 한 칸(반지름 0.5)이 아니면 `WALL_RADIUS`를 맞춰 주세요.

## 3. 게임 규칙 (팀 Game 클래스)

```python
from monster_game import MonsterGame

class Game(MonsterGame):
    def __init__(self, ..., stage=1):
        ...  # 플레이어, 거점, 구조물을 먼저 만들고
        self.init_monsters(stage)  # stage: 라운드 선택에서 고른 1~5
```

팀 `Game`이 가지고 있어야 하는 것 (몬스터가 읽거나 부름):

| 이름 | 내용 |
|---|---|
| `player.pos` | 플레이어 위치 `Vector2` (타일). 넉백 때 `.update()`로 값만 바꿈 |
| `player.radius` | 플레이어 판정 반지름 (UI 기준 0.35) |
| `core_pos` | 거점 가운데 `Vector2` (`BASE_CENTER`) |
| `walls` | 구조물 목록. 각각 `.pos`(칸 가운데 `Vector2`), `.hp` |
| `hurt_player(피해)` | 플레이어 체력 깎기 |
| `push_player(벡터)` | 넉백·몸 밀림. 벽·맵 장애물 안으로는 밀리지 않게 |
| `hurt_core(피해)` | 거점 체력 깎기 |

몬스터 쪽이 만드는 값 (`init_monsters`): `monsters`, `effects`, `events`, `notice`, `phase`, `stage`, `waves`, `wave`, `timer`, `warns`, `hunt`, `elite_members`

## 4. 매 프레임 (순서대로)

```python
# 플레이어 이동 (팀 코드)
self.update_monsters(dt)  # 1) 웨이브 진행 -> 몬스터 행동 -> 몸 충돌
for b in bullets:  # 2) 총알 (팀 코드)
    ...
    if self.hit_monsters(b.pos, 총알반지름, b.damage, b.vel):  # 맞으면 True
        b.alive = False
self.gold += self.collect_rewards()  # 3) 죽은 몬스터 정리, 얻은 골드
# 부서진 구조물 정리 (hp <= 0), 패배 판정 (팀 코드)
```

- `phase`: `PHASE_SHOP`(쉬는 시간) → `PHASE_WAVE` → … → 5웨이브 끝나면 `"win"`. 패배(`"lose"`)는 팀 코드가 정함
- `skip_break()`: 쉬는 시간을 끝내고 바로 다음 웨이브 (SOLO_MERGED에서는 N키)
- 예시: `example_game.py`의 `Game.update`

## 5. 그리기

```python
import monster_draw as MD
# camera: 화면 왼쪽 위의 월드 좌표 (타일, Vector2)
MD.draw_ground(surface, game, camera)   # 바닥 (구덩이, 돌진 경로, 산성 분사 범위) - 구조물보다 먼저
MD.draw_bodies(surface, game, camera)   # 몬스터 몸 (그림자 포함, 아래쪽이 앞) - 플레이어보다 먼저
MD.draw_effects(surface, game, camera)  # 폭발, 사망 모션, 장갑판 깨짐 - 플레이어 다음
MD.draw_overlay(surface, game, camera, draw_text)  # 예고 지점, 알림 문구, 쉬는 시간·웨이브 안내 - 맨 위
# draw_text: UI의 draw_text(surface, 글자, 위치, 크기, 색, center=True)
```

HUD 보스 체력바: `game.boss_bar()` → `(이름, 체력, 최대 체력)` 또는 `None`

## 6. 소리

```python
import monster_sound as MSOUND
MSOUND.update(game, dt, 음량)  # 매 프레임 (음량 0~1, UI 효과음 설정)
game.events.clear()            # update 다음에 비움
MSOUND.silence()               # 일시정지·결과 화면·메뉴로 나갈 때 (루프 소리 끄기)
```

믹서 채널 0~7번은 몬스터 루프 소리 전용으로 잡습니다 (`set_reserved`).

## 7. 팀원과 정할 것

1. **멀티플레이**: 지금은 `game.player` 한 명만 쫓고 때립니다. 여러 명이면 가장 가까운 플레이어를 고르게 바꿔야 합니다.
2. **구조물**: 벽 말고 터렛 같은 구조물도 몬스터가 막히고 때리게 하려면 `walls`에 같이 넣으면 됩니다.
3. **골드·체력 값**: 거점 체력(SOLO_MERGED는 800), 몬스터 골드, 웨이브 몬스터 수는 임시값입니다.
