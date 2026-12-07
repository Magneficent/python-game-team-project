import json
from functools import lru_cache
from pathlib import Path

#접속
DEFAULT_HOST = "127.0.0.1" #클라이언트가 처음 접속을 시도할 주소 (같은 PC)
BIND_HOST = "0.0.0.0" #서버가 기다릴 주소 (모든 네트워크)
PORT = 5555
MAX_PLAYERS = 4 #최대 접속 플레이어
TICK_RATE = 30 #ai
DT = 1.0 / TICK_RATE #ai
STATUS_EVERY = 3 #ai

#맵·거점 (거점은 맵 한가운데, 2×2 타일)
MAP_W = 40
MAP_H = 26
BASE_X, BASE_Y, BASE_W, BASE_H = 19, 12, 2, 2 #거점 좌표 및 크기
BASE_CENTER = (BASE_X + BASE_W / 2, BASE_Y + BASE_H / 2) #ai
BASE_MAX_HP = 800 #거점 체력

#돌, 쉬는 시간마다 다시 채워짐
STONE_X = [3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36] #거점 제외하고 채워야함, 거점 근처 및 너무 외곽은 피함
STONE_Y = [3,4,5,6,7,8,9,10,15,16,17,18,19,20,21,22,3,4,5,6,7,8,9,10,15,16,17,18,19,20]
STONE_AMOUNT = 12 #한 지점에 들어 있는 돌
PARMING_AMOUNT = 3 #한 번 채집할 때 얻는 양
PARMING_RANGE = 1.6 #채집 가능 거리
START_STONE = 6 #시작할 때 가진 돌

#건축
BUILD_RANGE = 4.0
STRUCT_HP = 80 #벽 체력
STRUCT_DEF = 0
#건축물 종류
BUILDS = {
    "wall": {"name": "벽", "cost": 4, "hp": 80},
    "turret": {"name": "포탑", "cost": 8, "hp": 60,
               "range": 6.0, "rate": 1.5, "damage": 9},
    "mine": {"name": "지뢰", "cost": 3},
}
BUILD_KINDS = tuple(BUILDS)
BASIC_BUILDS = ("wall",)


def build_cost(kind, character): #ai
    #건축물 하나의 돌 비용
    cost = BUILDS[kind]["cost"]
    return -(-cost // 2) if character == "engineer" else cost
REPAIR_BASE = 60 #건축가 수리 스킬: 거점 회복량
REPAIR_RANGE = 5.0 #수리 스킬: 이 거리 안의 벽은 최대 체력으로

#플레이어
PLAYER_RADIUS = 0.35
#쓰러지면 웨이브가 끝날 때까지 부활 못 함 (부활 증강이 있으면 아래 시간 뒤 부활)
MAX_LEVEL = 3 #캐릭터 최대 레벨
PLAYER_BULLET_SPEED = 22.0
INTERACT_COOLTIME = 0.35


SEE_ANGLE = 51 #시야
SEE_RANGE = 16.0 #시야 거리
SEE_NEAR = 2.0 #주변 시야(원형)
DARKNESS = 200

#캐릭터 4종 (hp 최대 체력, speed 초당 타일 이동 속도, defense 방어, damage 피해 배율, weapons 시작 무기, build_enable 건축 가능)
CHARACTERS = {
    "assault": {"name": "공격가", "hp": 110, "speed": 5.0, "defense": 0, "damage": 1.3,
                "weapons": ["smg", "shotgun"], "build_enable": False, #권총 대신 샷건
                "skills": ["grenade", "swap"]},
    "engineer": {"name": "건축가", "hp": 85, "speed": 4.8, "defense": 0, "damage": 0.85,
                 "weapons": ["pistol"], "build_enable": True,
                 "skills": ["mine", "repair"]},
    "scout": {"name": "정찰가", "hp": 95, "speed": 6.2, "defense": 0, "damage": 1.0,
              "weapons": ["pistol"], "build_enable": True,
              "skills": ["dash", "snipe"]},
    "tank": {"name": "탱커", "hp": 170, "speed": 4.5, "defense": 5, "damage": 0.9,
             "weapons": ["pistol"], "build_enable": True,
             "skills": ["shield", "taunt"]},
}

#기본 무기
NORMAL_WEAPONS = {
    "pistol": {"key": "pistol", "name": "권총", "damage": 11, "rate": 3.5, "range": 9.0},
    "shotgun": {"key": "shotgun", "name": "샷건", "damage": 8, "rate": 3.5, "range": 9.0 * 2 / 3,
                "pellets": 3, "spread": 10},
}
WEAPON_RANGE_PX = 48

SKILLS = {
    "grenade": {"name": "수류탄", "cooltime": 7.0, "damage": 45, "radius": 2.2,
                "range": 7.0, "flight": 0.6, "icon": "game/shop/items/ammo"},
    "swap": {"name": "무기 교체", "cooltime": 1, "icon": "game/shop/items/rapid"},
    "mine": {"name": "지뢰", "cooltime": 5.0, "damage": 55, "radius": 1.8,
             "trigger": 0.8, "max": 6, "icon": "game/shop/items/cooling"},
    "repair": {"name": "수리", "cooltime": 12.0, "icon": "game/shop/items/heal"},
    "dash": {"name": "대시", "cooltime": 4.0, "distance": 4.0, "icon": "game/shop/items/dash"},
    "snipe": {"name": "관통 저격", "cooltime": 8.0, "damage": 70, "range": 18.0,
              "width": 0.45, "icon": "game/shop/items/scope"},
    "shield": {"name": "방어막", "cooltime": 12.0, "amount": 40, "duration": 8.0,
               "range": 6.0, "icon": "game/shop/items/shield"},
    "taunt": {"name": "도발", "cooltime": 10.0, "duration": 4.0, "range": 6.0,
              "icon": "game/shop/items/vision"},
}

MONSTER_HP_MUL = 18 #1라운드 일반 몬스터 체력 배율
MONSTER_HP_MUL_PER_ROUND = 5 #라운드마다 더해지는 체력 배율
BOSS_HP_MUL = 10 #보스 체력 배율 (보스 HP 100 -> 1000)
BOSS_HP_MUL_PER_ROUND = 2
SPAWN_PARTY = {1: 0.7, 2: 0.9, 3: 1.15, 4: 1.4} #인원수별 일반 몬스터 수 배율
BOSS_HP_PARTY = {1: 0.55, 2: 0.6, 3: 0.8, 4: 1.0} #인원수별 보스 체력 비율 (적은 인원이면 약하게)
MONSTER_ATK_MUL = 3 #몬스터 공격력 배율
MONSTER_ATK_MUL_PER_ROUND = 0.5
KIND_ATK_MUL = {"sniper": 0.5} #종류별 추가 공격력 배율 (저격형은 거점에 너무 셈 → 절반)
MONSTER_SPEED_MUL = 2.0 #일반 몬스터 이동속도 배율 (기획서 1spd = 초당 0.5타일 -> 1타일)
MONSTER_BULLET_SPEED = 10.0
BOSS_PART_MUL = 8 #보스 부위 내구도(요격 포탑, 장갑판 파괴 누적 피해) 배율
#보스별 체력 비율: 생체 전함은 포탑이 탄을 막아 주므로 낮게 (거점에 닿으면 바로 패배하던 규칙은 삭제)
BOSS_KIND_HP = {"boss_transport": 0.7}

#처치 보상 (골드는 전원에게 같은 양, 노션 2주차 결정)
KILL_GOLD = {"default": 6, "armored": 12, "transport": 10, "sniper": 10, "breaker": 10,
             "machine_gun": 10, "boss": 150}
KILL_XP = {"default": 10, "boss": 200}

ROUNDS = [
    {"duration": 45, "spawns": [("base_melee", 14), ("player_melee", 8), ("base_ranged", 4)],
     "boss": None}, #각 라운드별 스폰 몬스터
    {"duration": 55, "spawns": [("base_melee", 14), ("player_melee", 10), ("armored", 4),
                                ("suicide", 6), ("player_ranged", 5), ("artillery", 3)],
     "boss": None},
    {"duration": 60, "spawns": [("base_melee", 14), ("player_melee", 10), ("breaker", 5),
                                ("machine_gun", 4), ("transport", 3), ("base_ranged", 5)],
     "boss": None},
    {"duration": 65, "spawns": [("base_melee", 16), ("player_melee", 12), ("sniper", 3),
                                ("puddle", 5), ("suicide", 8), ("armored", 5)],
     "boss": None},
    {"duration": 70, "spawns": [("base_melee", 18), ("player_melee", 14), ("armored", 6),
                                ("breaker", 6), ("machine_gun", 5), ("artillery", 4),
                                ("puddle", 4), ("sniper", 3)],
     "boss": ("boss_nest", 20)},
]
ROUND_COUNT = len(ROUNDS)
PREPARE_TIME = 30.0 #첫 웨이브 전 준비 시간 (채집·건축)
BREAK_TIME = 45.0 #웨이브 사이 쉬는 시간 (상점, 전원 준비하면 바로 다음 웨이브)
END_SCREEN_TIME = 6.0 #게임이 끝난 뒤 로비로 돌아가기까지(초)

#탈출 (노션 3주차: 헬기가 올 때까지 거점을 지키는 임무)
HELI_LANDING_TIME = 3.0
HELI_DEPART_TIME = 1.8
BOARD_RANGE = 2.5 #거점 중심에서 이 거리 안이면 탑승 가능

#상점 강화 최대 구매 횟수
UPGRADE_LIMIT = 5

CHARGE_TIME = 0.7 #정찰가 차지샷: 이 시간 이상 누르고 떼면 차지샷


def data(name): #ai
    return DATA[name]


def weapon(key):
    if key in NORMAL_WEAPONS:
        return NORMAL_WEAPONS[key]
    for row in data("weapons")["weapons"]:
        if row["key"] == key:
            return {"key": key, "name": row["name"], "damage": row["damage"],
                    "rate": row["rate"], "range": row["attack_range"] / WEAPON_RANGE_PX,
                    "price": row["price"], "sprite": row.get("sprite")}
    return None

DATA ={
    "progression": {"starting_money": 300, "starting_reroll_tickets": 1, "initial_required_xp": 100, "required_xp_per_level": 50},

    "augments": {"categories": {"skill":"기술", "stat":"스탯", "weapon":"무기"}, "choices": [
    {"id":"grenade_rounds", "class":"assault", "name":"유탄", "category":"weapon", "description":"총알이 적에게 맞으면 작게 터져 주변 적에게도 피해를 줍니다.", "icon_path":"augment/icons/firepower.png", "effect_type":"grenade_rounds", "params":{"radius":1.2, "ratio":0.4}, "stat":"명중 시 폭발 (피해 40%)", "stackable":False},
    {"id":"swap_power", "class":"assault", "name":"교체 사격", "category":"skill", "description":"무기를 바꾸면 5초 동안 총 피해가 2배가 됩니다.", "icon_path":"augment/icons/training.png", "effect_type":"swap_power", "params":{"duration":5, "mul":2.0}, "stat":"교체 후 5초 피해 ×2", "stackable":False},
    {"id":"slow_rounds", "class":"assault", "name":"둔화탄", "category":"weapon", "description":"총알에 맞은 적이 잠시 느려집니다.", "icon_path":"augment/icons/strider.png", "effect_type":"slow_rounds", "params":{"mul":0.6, "duration":1.5}, "stat":"맞은 적 1.5초 40% 감속", "stackable":False},
    {"id":"lifesteal", "class":"assault", "name":"흡혈", "category":"stat", "description":"총알로 준 피해의 일부만큼 체력을 회복합니다.", "icon_path":"augment/icons/first_aid.png", "effect_type":"lifesteal", "params":{"ratio":0.08}, "stat":"준 피해의 8% 회복", "stackable":False},
    {"id":"akimbo", "class":"assault", "name":"아킴보", "category":"weapon", "description":"들고 있는 총을 하나 더 들어 두 발씩 쏩니다. 25초마다 10초 동안 자동으로 켜집니다.", "icon_path":"augment/icons/training.png", "effect_type":"akimbo", "params":{"duration":10, "cooldown":25, "spread":0.25}, "stat":"10초 동안 2연발", "stackable":False},

    {"id":"guard_ally", "class":"tank", "name":"수호 방패", "category":"skill", "description":"10초마다 근처에서 가장 많이 다친 팀원에게 방패를 줘 받는 피해를 줄입니다.", "icon_path":"augment/icons/iron_skin.png", "effect_type":"guard_ally", "params":{"interval":10, "duration":5, "reduction":0.3, "range":6.0}, "stat":"5초 동안 받는 피해 -30%", "stackable":False},
    {"id":"hp_power", "class":"tank", "name":"강철 의지", "category":"stat", "description":"남은 체력 비율만큼 공격력이 올라갑니다.", "icon_path":"augment/icons/survivor.png", "effect_type":"hp_power", "params":{"max_bonus":0.5}, "stat":"공격력 최대 +50%", "stackable":False},
    {"id":"invincible", "class":"tank", "name":"불굴", "category":"skill", "description":"체력이 30% 아래로 떨어지면 2초 동안 무적이 됩니다.", "icon_path":"augment/icons/iron_skin.png", "effect_type":"invincible", "params":{"threshold":0.3, "duration":2, "cooldown":25}, "stat":"2초 무적 (25초마다)", "stackable":False},
    {"id":"taunt_all", "class":"tank", "name":"전장 도발", "category":"skill", "description":"도발을 사용합니다. 거점 공격형 몬스터와 보스는 제외됩니다.", "icon_path":"augment/icons/survivor.png", "effect_type":"taunt_all", "params":{}, "stat":"도발 범위 맵 전체", "stackable":False},
    {"id":"thorns", "class":"tank", "name":"가시 갑옷", "category":"stat", "description":"받은 피해의 일부를 가까이 있는 적에게 돌려줍니다.", "icon_path":"augment/icons/iron_skin.png", "effect_type":"thorns", "params":{"ratio":0.1, "range":2.5}, "stat":"받은 피해 10% 반사", "stackable":False},

    {"id":"charge_shot", "class":"scout", "name":"차지샷", "category":"weapon", "description":"마우스를 누르고 있다가 떼면 쏩니다. 충분히 모으면 강한 탄이 적 2마리를 관통합니다.", "icon_path":"augment/icons/firepower.png", "effect_type":"charge_shot", "params":{"mul":2.5, "pierce":2}, "stat":"차지 피해 ×2.5, 2마리 관통", "stackable":False},
    {"id":"dodge", "class":"scout", "name":"회피", "category":"stat", "description":"일정 확률로 공격을 무시합니다.", "icon_path":"augment/icons/strider.png", "effect_type":"dodge", "params":{"chance":0.15}, "stat":"15% 확률 피해 무시", "stackable":False},
    {"id":"stealth", "class":"scout", "name":"은신", "category":"skill", "description":"체력이 50% 아래일 때 맞으면 2초 동안 몬스터의 목표에서 빠집니다.", "icon_path":"augment/icons/strider.png", "effect_type":"stealth", "params":{"threshold":0.5, "duration":2, "cooldown":15}, "stat":"2초 은신 (15초마다)", "stackable":False},
    {"id":"mark", "class":"scout", "name":"집중 공격", "category":"skill", "description":"내가 맞힌 적은 잠시 동안 아군에게 2배 피해를 받습니다.", "icon_path":"augment/icons/firepower.png", "effect_type":"mark", "params":{"duration":4, "mul":2.0}, "stat":"표시한 적 아군 피해 ×2", "stackable":False},
    {"id":"knockback", "class":"scout", "name":"넉백탄", "category":"weapon", "description":"총알에 맞은 적이 뒤로 밀려납니다.", "icon_path":"augment/icons/training.png", "effect_type":"knockback", "params":{"distance":0.6}, "stat":"맞은 적 0.6칸 밀기", "stackable":False},

    {"id":"more_builds", "class":"engineer", "name":"건축 확장", "category":"skill", "description":"포탑·울타리·지뢰를 지을 수 있습니다. R키로 지을 건축물을 바꿉니다.", "icon_path":"augment/icons/survivor.png", "effect_type":"more_builds", "params":{}, "stat":"건축물 3종 추가", "stackable":False},
    {"id":"detonate", "class":"engineer", "name":"자폭 장치", "category":"weapon", "description":"내가 지은 건축물이 부서지면 그 자리에서 터져 주변 적에게 피해를 줍니다.", "icon_path":"augment/icons/firepower.png", "effect_type":"detonate", "params":{"radius":2.0, "damage":50}, "stat":"파괴 시 폭발 피해 50", "stackable":False},
    {"id":"repair_drone", "class":"engineer", "name":"수리 드론", "category":"skill", "description":"내 주변의 다친 건축물을 천천히 자동으로 고칩니다.", "icon_path":"augment/icons/first_aid.png", "effect_type":"repair_drone", "params":{"range":5.0, "rate":4}, "stat":"반경 5칸 초당 4 수리", "stackable":False},
    {"id":"base_blast", "class":"engineer", "name":"거점 방출", "category":"weapon", "description":"거점 근처에 적이 몰리면 거점 체력을 조금 써서 주변 적에게 피해를 줍니다.", "icon_path":"augment/icons/firepower.png", "effect_type":"base_blast", "params":{"interval":15, "cost":40, "radius":4.0, "damage":60, "min_monsters":3}, "stat":"거점 체력 40 → 주변 피해 60", "stackable":False},
    {"id":"base_guard", "class":"engineer", "name":"거점 보호막", "category":"stat", "description":"거점 체력이 30% 아래로 떨어지면 3초 동안 거점이 피해를 받지 않습니다.", "icon_path":"augment/icons/iron_skin.png", "effect_type":"base_guard", "params":{"threshold":0.3, "duration":3, "cooldown":60}, "stat":"거점 3초 무적", "stackable":False},

    {"id":"delay_triple", "class":"common", "name":"인내", "category":"skill", "description":"이번에는 효과가 없지만, 다음 레벨 업 때 증강을 3번 고릅니다.", "icon_path":"augment/icons/training.png", "effect_type":"delay_triple", "params":{"count":3}, "stat":"다음 증강 3번", "stackable":False},
    {"id":"extra_life", "class":"common", "name":"부활", "category":"stat", "description":"쓰러지면 5초 뒤 한 번 다시 일어납니다.", "icon_path":"augment/icons/survivor.png", "effect_type":"extra_life", "params":{"count":1}, "stat":"부활 1번", "stackable":False},
    {"id":"gold_rush", "class":"common", "name":"골드 러시", "category":"stat", "description":"경험치를 받지 않는 대신 몬스터 처치 골드를 2배로 받습니다.", "icon_path":"augment/icons/strider.png", "effect_type":"gold_rush", "params":{"mul":2}, "stat":"경험치 X · 골드 ×2", "stackable":False}
  ]},

    "shop": {"items": [
    {"key":"heal", "name":"응급 치료제", "price":50, "description":"현재 체력을 최대 30 회복합니다.", "effect":"heal", "amount":30, "icon":"shop/items/heal.png"},
    {"key":"vitality", "name":"체력 강화", "price":150, "description":"최대 체력이 20 증가합니다.", "effect":"max_health", "amount":20, "icon":"shop/items/vitality.png"},
    {"key":"boots", "name":"신속 강화", "price":150, "description":"이동 속도가 10% 증가합니다.", "effect":"speed", "amount":0.10, "icon":"shop/items/boots.png"},
    {"key":"ammo", "name":"공격력 강화", "price":200, "description":"공격력이 10% 증가합니다.", "effect":"attack_damage_multiplier", "amount":0.10, "icon":"shop/items/ammo.png"},
    {"key":"shield", "name":"방어 강화", "price":200, "description":"공격으로 받는 피해가 10% 감소합니다.", "effect":"damage_reduction", "amount":0.10, "icon":"shop/items/shield.png"},
    {"key":"experience", "name":"경험치 보급", "price":100, "description":"경험치 50을 획득합니다. 경험치 배율이 적용됩니다.", "effect":"experience", "amount":50, "icon":"shop/items/experience.png"}
  ]},
    "weapons": {"weapons": [
        {"key":"smg", "name":"기관단총", "price":120, "damage":16, "rate":6, "attack_range":420, "muzzle_x":21, "sprite":"game/weapons/smg.png", "icon":"shop/items/smg.png"},
        {"key":"rifle", "name":"전술 소총", "price":200, "damage":32, "rate":4, "attack_range":615, "muzzle_x":28, "sprite":"game/weapons/rifle.png", "icon":"shop/items/rifle.png"}
    ]}
}