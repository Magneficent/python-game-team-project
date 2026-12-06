"""게임 수치 모음 (서버·클라이언트 공용, 표준 라이브러리만).

- 좌표·거리는 모두 '타일' 단위다. 클라이언트는 1타일을 renderer.TILE 픽셀로 그린다.
- 밸런스를 바꿀 때는 이 파일과 common/data/*.json만 고치면 된다 (코드 수정 불필요).
- 노션 「PEW PEW 서버 설계서」에서 '미정(회색)'이던 값은 여기서 임시로 정했다.
"""

import json
from functools import lru_cache
from pathlib import Path

# ---------------------------------------------------------------
# 접속
# ---------------------------------------------------------------
DEFAULT_HOST = "127.0.0.1"  # 클라이언트가 처음 접속을 시도할 주소 (같은 PC)
BIND_HOST = "0.0.0.0"  # 서버가 기다릴 주소 (모든 네트워크)
PORT = 5555
MAX_PLAYERS = 4
TICK_RATE = 30  # 서버 게임 루프 횟수 (초당)
DT = 1.0 / TICK_RATE
STATUS_EVERY = 3  # my_status를 몇 틱마다 보낼지 (30Hz / 3 = 10Hz)

# ---------------------------------------------------------------
# 맵·거점 (거점은 맵 한가운데, 2×2 타일)
# ---------------------------------------------------------------
MAP_W = 40
MAP_H = 26
BASE_X, BASE_Y, BASE_W, BASE_H = 19, 12, 2, 2  # 거점 왼쪽 위 칸과 크기
BASE_CENTER = (BASE_X + BASE_W / 2, BASE_Y + BASE_H / 2)
BASE_MAX_HP = 800
BASE_DEF = 0

# 돌 지점 (칸 좌표). [4주차] 건축 재화는 '돌'로 통일하고, 쉬는 시간마다 다시 채워진다
#   (1주차의 "한 번 캐면 다시 생기지 않음"을 4주차 회의에서 "돌은 재생성"으로 바꿈)
STONE_NODES = [
    (4, 4), (10, 3), (30, 3), (36, 5), (3, 12), (37, 13), (5, 21),
    (12, 22), (27, 22), (35, 21), (14, 8), (26, 8), (13, 18), (26, 18),
]
STONE_AMOUNT = 12  # 한 지점에 들어 있는 돌
GATHER_AMOUNT = 3  # 한 번 채집할 때 얻는 양
GATHER_RANGE = 1.6  # 채집 가능 거리(플레이어 중심 ~ 칸 중심)
START_STONE = 6  # [4주차] 시작할 때 가진 돌

# ---------------------------------------------------------------
# 건축
# ---------------------------------------------------------------
BUILD_RANGE = 4.0  # 플레이어 중심 ~ 지을 칸 중심 최대 거리
STRUCT_HP = 80  # 벽 체력 (BUILDS["wall"]["hp"]와 같음)
STRUCT_DEF = 0
# [4주차] 건축물 종류. cost = 돌, 건축가는 절반(올림). 'wall'만 기본이고
#   나머지는 건축가 증강 「건축물 종류 추가」(more_builds)를 고르면 열림
BUILDS = {
    "wall": {"name": "벽", "cost": 4, "hp": 80},
    "fence": {"name": "울타리", "cost": 2, "hp": 40},  # 싸고 약한 벽
    "turret": {"name": "포탑", "cost": 8, "hp": 60,  # 가까운 몬스터를 자동으로 쏨
               "range": 6.0, "rate": 1.5, "damage": 9},
    "mine": {"name": "지뢰", "cost": 3},  # 지뢰 스킬과 같은 지뢰를 돌로 설치
}
BUILD_KINDS = tuple(BUILDS)
BASIC_BUILDS = ("wall",)


def build_cost(kind, character):
    """[4주차] 건축물 하나의 돌 비용. 건축가는 절반(올림)."""
    cost = BUILDS[kind]["cost"]
    return -(-cost // 2) if character == "engineer" else cost
REPAIR_BASE = 60  # 건축가 수리 스킬: 거점 회복량
REPAIR_RANGE = 5.0  # 수리 스킬: 이 거리 안의 벽은 최대 체력으로

# ---------------------------------------------------------------
# 플레이어
# ---------------------------------------------------------------
PLAYER_RADIUS = 0.35
# [4주차] 쓰러지면 그 웨이브가 끝날 때까지 부활하지 못함 (클리어 후 쉬는 시간에 부활).
#   아래 시간은 공통 증강 「부활(1번)」을 가진 사람에게만 쓰임
RESPAWN_TIME = 5.0
MAX_LEVEL = 3  # [4주차] 캐릭터 최대 레벨 (레벨 업으로는 증강을 주지 않음)
PLAYER_BULLET_SPEED = 22.0  # 초당 타일
INTERACT_COOLDOWN = 0.35

# [시야] 플레이어는 바라보는(조준) 방향의 부채꼴만 보이고 나머지는 어둡게 가려짐 (클라이언트가 그림)
VISION_ANGLE = 45  # 시야 부채꼴의 전체 각도(도): 조준 방향 기준 왼쪽 22.5도 + 오른쪽 22.5도
VISION_RANGE = 16.0  # 시야 거리(타일). 화면 중심~모서리(약 15타일)보다 길면 화면 끝까지 보임
VISION_NEAR = 2.0  # [수정] 1.2 → 2.0: 내 캐릭터 주변은 이 반지름(타일)만큼 항상 보임 (주변 적이 더 잘 보이게)
VISION_DARK = 250  # 어둠의 진하기 (0 = 투명 ~ 255 = 완전히 검정)

# 캐릭터 4종 (노션 2주차 회의 + feature/ui의 직업 ID)
#   hp: 최대 체력, speed: 초당 타일, defense: 피해 공식의 def,
#   damage: 무기 피해 배율, weapons: 시작 무기, can_build: 건축 가능 여부
CHARACTERS = {
    "assault": {"name": "공격가", "hp": 110, "speed": 5.0, "defense": 0, "damage": 1.3,
                "weapons": ["smg", "shotgun"], "can_build": False,  # [수정] 권총 대신 샷건
                "skills": ["grenade", "swap"]},
    "engineer": {"name": "건축가", "hp": 85, "speed": 4.8, "defense": 0, "damage": 0.85,
                 "weapons": ["pistol"], "can_build": True,
                 "skills": ["mine", "repair"]},
    "scout": {"name": "정찰가", "hp": 95, "speed": 6.2, "defense": 0, "damage": 1.0,
              "weapons": ["pistol"], "can_build": True,
              "skills": ["dash", "snipe"]},
    "tank": {"name": "탱커", "hp": 170, "speed": 4.5, "defense": 5, "damage": 0.9,
             "weapons": ["pistol"], "can_build": True,
             "skills": ["shield", "taunt"]},
}
CHARACTER_IDS = tuple(CHARACTERS)

# 기본 무기 (상점 무기는 common/data/weapons.json). range는 타일
BASE_WEAPONS = {
    "pistol": {"key": "pistol", "name": "권총", "damage": 11, "rate": 3.5, "range": 9.0},
    # [수정] 공격가 샷건: 한 번 쏘면 3발(pellets)이 부채꼴로 나감. 피해·연사는 권총과 같고,
    #   사거리는 권총(9칸)의 2/3인 6칸. spread = 탄 사이 각도(도)
    "shotgun": {"key": "shotgun", "name": "샷건", "damage": 11, "rate": 3.5, "range": 9.0 * 2 / 3,
                "pellets": 3, "spread": 10},
}
WEAPON_RANGE_PX = 48  # weapons.json의 attack_range(px)를 타일로 바꿀 때 나누는 값

# 스킬: slot 0 = Q, slot 1 = E
#   cooldown(초)와 스킬별 수치. icon은 클라이언트 HUD 이미지 경로
SKILLS = {
    "grenade": {"name": "수류탄", "cooldown": 7.0, "damage": 45, "radius": 2.2,
                "range": 7.0, "flight": 0.6, "icon": "game/shop/items/ammo"},
    "swap": {"name": "무기 교체", "cooldown": 0.5, "icon": "game/shop/items/rapid"},
    "mine": {"name": "지뢰", "cooldown": 5.0, "damage": 55, "radius": 1.8,
             "trigger": 0.8, "max": 6, "icon": "game/shop/items/cooling"},
    "repair": {"name": "수리", "cooldown": 12.0, "icon": "game/shop/items/heal"},
    "dash": {"name": "대시", "cooldown": 4.0, "distance": 4.0, "icon": "game/shop/items/dash"},
    "snipe": {"name": "관통 저격", "cooldown": 8.0, "damage": 70, "range": 18.0,
              "width": 0.45, "icon": "game/shop/items/scope"},
    "shield": {"name": "방어막", "cooldown": 12.0, "amount": 40, "duration": 8.0,
               "range": 6.0, "icon": "game/shop/items/shield"},
    "taunt": {"name": "도발", "cooldown": 10.0, "duration": 4.0, "range": 6.0,
              "icon": "game/shop/items/vision"},
}
SCOUT_FAR_BONUS = 0.06  # 정찰가: 4타일을 넘는 거리 1타일마다 피해 +6% (노션: 멀리 있는 적 추가 피해)
SCOUT_FAR_START = 4.0

# ---------------------------------------------------------------
# 몬스터 수치 보정 (몬스터 기획서의 hp/atk는 '1' 단위라 실제 게임 크기로 키움)
# ---------------------------------------------------------------
MONSTER_HP_MUL = 18  # 1라운드 일반 몬스터 체력 배율
MONSTER_HP_MUL_PER_ROUND = 5  # 라운드마다 더해지는 체력 배율
BOSS_HP_MUL = 10  # 보스 체력 배율 (보스 HP 100 -> 1000)
BOSS_HP_MUL_PER_ROUND = 2
SPAWN_PARTY = {1: 0.7, 2: 0.9, 3: 1.15, 4: 1.4}  # 인원수별 일반 몬스터 수 배율
BOSS_HP_PARTY = {1: 0.55, 2: 0.6, 3: 0.8, 4: 1.0}  # 인원수별 보스 체력 비율 (적은 인원이면 약하게)
MONSTER_ATK_MUL = 3  # 몬스터 공격력 배율
MONSTER_ATK_MUL_PER_ROUND = 0.5
KIND_ATK_MUL = {"sniper": 0.5}  # 종류별 추가 공격력 배율 (저격형은 거점에 너무 셈 → 절반)
MONSTER_SPEED_MUL = 2.0  # 일반 몬스터 이동속도 배율 (기획서 1spd = 초당 0.5타일 -> 1타일)
MONSTER_BULLET_SPEED = 10.0
BOSS_PART_MUL = 8  # 보스 부위 내구도(요격 포탑, 장갑판 파괴 누적 피해) 배율
# 보스별 체력 비율: 생체 전함은 거점에 닿으면 바로 패배이고 포탑이 탄을 막아 주므로 낮게
BOSS_KIND_HP = {"boss_transport": 0.7}

# 처치 보상 (골드는 전원에게 같은 양, 노션 2주차 결정)
KILL_GOLD = {"default": 6, "armored": 12, "transport": 10, "sniper": 10, "breaker": 10,
             "machine_gun": 10, "boss": 150}
KILL_XP = {"default": 10, "boss": 200}

# ---------------------------------------------------------------
# 라운드 (스테이지). 노션: 스테이지 → 상점 → 스테이지 … → 최종 스테이지
#   duration: 몬스터가 나오는 시간(초). 시간이 끝나고 남은 적을 모두 잡으면 클리어
#   spawns: (몬스터 종류, 마릿수) - duration 동안 고르게 나뉘어 등장
#   boss: (보스 종류, 등장 시각(초)) 또는 None
# ---------------------------------------------------------------
ROUNDS = [
    {"duration": 45, "spawns": [("base_melee", 14), ("player_melee", 8), ("base_ranged", 4)],
     "boss": None},
    {"duration": 55, "spawns": [("base_melee", 14), ("player_melee", 10), ("armored", 4),
                                ("suicide", 6), ("player_ranged", 5), ("artillery", 3)],
     "boss": None},
    {"duration": 60, "spawns": [("base_melee", 14), ("player_melee", 10), ("breaker", 5),
                                ("machine_gun", 4), ("transport", 3), ("base_ranged", 5)],
     "boss": ("boss_iron", 20)},
    {"duration": 65, "spawns": [("base_melee", 16), ("player_melee", 12), ("sniper", 3),
                                ("puddle", 5), ("suicide", 8), ("armored", 5)],
     "boss": ("boss_transport", 15)},
    {"duration": 70, "spawns": [("base_melee", 18), ("player_melee", 14), ("armored", 6),
                                ("breaker", 6), ("machine_gun", 5), ("artillery", 4),
                                ("puddle", 4), ("sniper", 3)],
     "boss": ("boss_nest", 20)},
]
ROUND_COUNT = len(ROUNDS)  # [4주차] 라운드 = 웨이브. 5웨이브를 클리어하면 헬기 탈출
# [4주차] 증강은 1웨이브 전(준비 시간)에 1번 + 웨이브 사이 쉬는 시간마다 1번 = 총 5번
#   준비 시간에 증강까지 고르므로 12초 → 20초로 늘림 (임시값)
PREPARE_TIME = 20.0  # 첫 웨이브 전 준비 시간 (증강·채집·건축)
BREAK_TIME = 30.0  # 웨이브 사이 쉬는 시간 (상점·증강, 전원 준비하면 바로 다음 웨이브)
END_SCREEN_TIME = 6.0  # 게임이 끝난 뒤 로비로 돌아가기까지(초)

# 탈출 (노션 3주차: 헬기가 올 때까지 거점을 지키는 임무)
HELI_LANDING_TIME = 3.0
HELI_DEPART_TIME = 1.8
BOARD_RANGE = 2.5  # 거점 중심에서 이 거리 안이면 탑승 가능

# 상점 강화 최대 구매 횟수
UPGRADE_LIMIT = 5

# [4주차] 진행 저장(PROGRESS_PATH)은 지움: 회의 결정 "스테이지 이어하기 X" → 항상 1웨이브부터

# ---------------------------------------------------------------
# [4주차] 자동으로 발동하는 증강 효과의 수치 (수치는 임의, 회의 결정 "대충 아무거나")
#   증강 카드마다 고유 수치는 common/data/augments.json의 params에 있음
# ---------------------------------------------------------------
CHARGE_TIME = 0.7  # 정찰가 차지샷: 이 시간 이상 누르고 떼면 차지샷
MARK_TIME = 4.0  # 정찰가 집중공격: 표시가 남는 시간(초)

# ---------------------------------------------------------------
# 공용 JSON 데이터 (상점·증강·무기·성장)
# ---------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=None)
def data(name):
    """common/data/<name>.json을 읽어 돌려준다 (서버·클라이언트 공용)."""
    return json.loads((DATA_DIR / f"{name}.json").read_text(encoding="utf-8"))


def weapon(key):
    """무기 key -> {name, damage, rate, range(타일)}. 없으면 None."""
    if key in BASE_WEAPONS:
        return BASE_WEAPONS[key]
    for row in data("weapons")["weapons"]:
        if row["key"] == key:
            return {"key": key, "name": row["name"], "damage": row["damage"],
                    "rate": row["rate"], "range": row["attack_range"] / WEAPON_RANGE_PX,
                    "price": row["price"], "sprite": row.get("sprite")}
    return None
