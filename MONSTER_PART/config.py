# 시험용 config: 팀 config.py 대신 test_monsters.py·example_game.py를 돌릴 때만 씀 (팀 게임에는 복사하지 않음)
# 값은 SOLO_MERGED/config.py(UI 설정)와 같음. 팀 config.py에 같은 이름이 있으면 그 값을 씀
from pathlib import Path

# ---------- 팀 config에 있어야 하는 값 (몬스터 파트가 씀) ----------
MAP_W = 50
MAP_H = 50
BASE_W = 3
BASE_H = 3
BASE_CENTER = (25, 25)
SCREEN_SIZE = (1280, 720)
TILE_SIZE = 50
TILE = TILE_SIZE
DRAW_ROWS = {"down": 0, "up": 1, "left": 2, "right": 3} #스프라이트 시트의 방향별 줄
ASSETS = Path(__file__).resolve().parent / "assets"
UI_IMAGES = ASSETS / "images"
PHASE_SHOP = "shop" #쉬는 시간 (상인 등장)

# ---------- 예시 게임(example_game.py)만 쓰는 값 ----------
CHARACTERS = {"assault": {"hp": 110}}
DEFAULT_CHARACTER = "assault"
PREVIEW_SPAWN = (27.1, 25)
CORE_HP = 800
START_GOLD = 50
PLAYER_RADIUS = 0.35
BULLET_RADIUS = 0.1
BULLET_SPEED = 15
BULLET_DAMAGE = 12
FIRE_RATE = 8
WALL_HP = 80

from monster_config import *  # noqa: E402,F401,F403  (팀 config.py에도 맨 아래에 이 줄)
