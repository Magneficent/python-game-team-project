import pygame
import math
import config as C
#[AI: Claude] 시작
import random   # 증강 카드를 무작위로 고를 때 씀
# 게임 진행: 몬스터 파트의 웨이브·몬스터 클래스와 위치 계산용 Vector2
from pygame.math import Vector2
import monsters as Mon
from monster_game import MonsterGame
#[AI] 끝




def buy(value, item):
    if (value["gold"] < item["price"]):
        return False
    value["gold"] = value["gold"] - item["price"]
    return True

def use_item(values, player, item):
    if(item["event"] == "heal"):
        if(values["hp"] + item["amount"] > values["max_hp"]):
            values["hp"] = values["max_hp"]
        else:
            values["hp"] = values["hp"] + item["amount"]
    elif(item["event"] == "hp_up"):
        values["max_hp"] = values["max_hp"] + item["amount"]
        values["hp"] = values["hp"] + item["amount"]
    elif(item["event"] == "speed_up"):
        player["speed"] = player["speed"] + item["amount"]

#[AI: Claude] 시작
def make_gun(name):
    gun = dict(C.WEAPONS[name])
    gun["name"] = name
    gun["ammo_left"] = gun["ammo"]
    gun["reload_until"] = 0.0
    gun["cooldown"] = 0.0
    gun["reload_left"] = 0.0
    return gun
#[AI] 끝

def reload(gun):
    if (gun["reload_left"] <= 0):
        gun["reload_left"] = gun["reload"]

#[AI: Claude] 시작
def update_and_shoot(gun, dt, trigger, x, y, dx, dy):
    # 1) 시간 갱신: 누르지 않아도 항상 해야 재장전·대기가 멈추지 않음
    gun["cooldown"] -= dt
    if gun["reload_left"] > 0:                # 재장전 중이면
        gun["reload_left"] -= dt
        if gun["reload_left"] <= 0:           # 재장전 끝 → 탄창 가득
            gun["reload_left"] = 0.0
            gun["ammo_left"] = gun["ammo"]

    # 2) 방아쇠를 안 당겼으면 여기서 끝
    if not trigger:
        return None

    # 3) 발사 대기 중이거나 탄이 없으면(재장전 중 포함) 못 쏨
    if gun["cooldown"] > 0 or gun["ammo_left"] <= 0:
        return None

    # 4) 한 발 쏘기
    gun["ammo_left"] -= 1                     # 탄 1 사용
    gun["cooldown"] = 60 / gun["rapid"]       # rapid = 1분에 쏘는 발 수 → 한 발 간격(초)
    if gun["ammo_left"] == 0:                 # 마지막 탄이면 자동 재장전 시작
        gun["reload_left"] = gun["reload"]

    bullet = create_bullet(x, y, dx, dy, 15, 1.0)
    bullet["damage"] = gun["dmg"]             # 몬스터에게 줄 피해 = 그 총의 dmg
    return bullet
#[AI] 끝

# 정찰가 기본 능력치
PLAYER_HITBOX = 0.7
PLAYER_SPEED = 4
PLAYER_MAX_HP = 80
VISION_RADIUS = 3

# 대쉬 설정
dash_distance = 1.5
dash_cooldown = 7
#[AI: Claude] 시작
DASH_STEP = 0.1   # 대쉬를 이 거리(칸)씩 나눠 움직이며 벽에 막히는지 확인
#[AI] 끝


#[AI: Claude] 시작
SCOUT_GUN = make_gun("dmr")
#[AI] 끝

#[AI: Claude] 시작
def create_scout(start_x, start_y):
    """정찰가 플레이어 정보를 만든다. (start_x, start_y)에서 시작"""
    return {
        "job": "scout",
        "x": start_x,
        "y": start_y,
        "speed": PLAYER_SPEED,
        "radius": PLAYER_HITBOX / 2,
        "health": PLAYER_MAX_HP,
        "max_health": PLAYER_MAX_HP,
        "vision_radius": VISION_RADIUS,
        "last_move_x": 0,
        "last_move_y": -1,
        "last_dash_time": -dash_cooldown,
        "current_gun" : dict(SCOUT_GUN),   # 복사본: 판마다 탄·재장전이 새로 시작
    }

# [수정] walls를 받음: 벽을 뛰어넘지 않게 함 (없으면 벽 확인 안 함)
def scout_dash(player, current_time, WIDTH, HEIGHT, walls=()):
    """정찰가가 마지막 이동 방향으로 대쉬한다."""
    if current_time - player["last_dash_time"] < dash_cooldown:
        return False
#[AI] 끝
    #[AI: Claude] 시작
    # [수정] 한 번에 dash_distance만큼 옮기면 벽을 뛰어넘으므로
    # DASH_STEP칸씩 나눠 움직이다가 벽에 막히면 그 앞에서 멈춤
    steps = math.ceil(dash_distance / DASH_STEP)
    step = dash_distance / steps
    for _ in range(steps):
        if not try_move(player, player["last_move_x"] * step, player["last_move_y"] * step,
                        WIDTH, HEIGHT, walls):
            break
    #[AI] 끝
    #[AI: ChatGPT] 시작
    player["last_dash_time"] = current_time

    return True
#[AI] 끝


# 탱커 기본 능력치
TANKER_SPEED = 4
TANKER_MAX_HP = 200
TANKER_RADIUS = 0.35
TANKER_GUN = make_gun("smg")

#[AI: ChatGPT] 시작
def create_tanker(start_x, start_y):
    """탱커 플레이어 정보를 만든다."""
    return {
        "job": "tanker",
        "x": start_x,
        "y": start_y,
        "speed": TANKER_SPEED,
        "radius": TANKER_RADIUS,
        "max_health": TANKER_MAX_HP,
        "health": TANKER_MAX_HP,
        #[AI: Claude] 시작
        "current_gun": dict(TANKER_GUN),   # 복사본: 판마다 탄·재장전이 새로 시작
        #[AI] 끝
    }

#[AI] 끝

#[AI: Claude] 시작
# [수정] 탱커 피해 감소 삭제: TANKER_DAMAGE_REDUCTION, "damage_reduction" 키, tanker_take_damage
# 플레이어 피해는 Game.hurt_player가 처리해서 이 값과 함수는 쓰이지 않았음
#[AI] 끝

#[AI: Claude] 시작
def is_crash(x1, y1, radius1, x2, y2, radius2):
    """두 원이 닿았는지 확인한다. (플레이어-적, 플레이어-재료 모두 사용)"""

    dx = x1 - x2
    dy = y1 - y2

    distance = math.hypot(dx, dy)

    if distance <= radius1 + radius2:

        return True

    return False

def take_heal(player, heal, max_health):
    """플레이어의 체력을 증가시킨다."""
    new_health = player["health"] + heal
    player["health"] = max(0, min(max_health, new_health))
    return player["health"]

def take_damage(player, damage, max_health):
    """플레이어의 데미지를 계산한다."""
    new_health = player["health"] - damage
    player["health"] = max(0, min(max_health, new_health))
    return player["health"]
#[AI] 끝

# 공격가 기본 능력치
ASSAULT_HITBOX = 0.7
ASSAULT_SPEED = 4
ASSAULT_MAX_HP = 100
#[AI: Claude] 시작
ASSAULT_GUN1 = make_gun("ar")
ASSAULT_GUN2 = make_gun("shotgun")
#[AI] 끝

#[AI: Claude] 시작
class Assault:
   def create_assault(start_x, start_y):
        """공격가 플레이어 정보를 만든다. (start_x, start_y)에서 시작"""
        gun1 = dict(ASSAULT_GUN1)   # 복사본: 판마다 탄·재장전이 새로 시작
        return {
            "job": "assault",
            "x": start_x,
            "y": start_y,
            "speed": ASSAULT_SPEED,
            "radius": ASSAULT_HITBOX / 2,
            "health": ASSAULT_MAX_HP,
            "gun1": gun1,
            "gun2": dict(ASSAULT_GUN2),
            "current_gun": gun1,
    }
 #[AI] 끝

   def skill_assault(player, keys):
        """공격가가 무기을 변경합니다."""
        
        if int(keys[pygame.K_1]) == 1:
             player["current_gun"] = player["gun1"]
        if int(keys[pygame.K_2]) == 1:
             player["current_gun"] = player["gun2"]

        return player["current_gun"]

#[AI: Claude] 시작
# [수정] 안 쓰는 상수 SHOTGUN_AMMO, SHOTGUN_ANGLE 삭제 (퍼짐 각도는 shotgun 함수의 (-10, 0, 10))
#[AI] 끝

def shotgun(gun, bullet):
    if(gun["name"] != "shotgun"):
        return False
#[AI: Claude] 시작
    pellets = []
    for angle in (-10, 0, 10):
        d = Vector2(bullet["dx"], bullet["dy"]).rotate(angle)   # 방향을 angle도만큼 돌림
        pellet = dict(bullet)                   # 위치·속도·사거리·피해를 그대로 복사
        pellet["dx"] = d.x                      # 방향만 바꿈
        pellet["dy"] = d.y
        pellets.append(pellet)
    return pellets
#[AI] 끝

# 건축가 기본 능력치
ENGINEER_HITBOX = 0.7
ENGINEER_SPEED = 4
ENGINEER_MAX_HP = 100
ENGINEER_GUN = make_gun("pistol")
REPAIR_HP = 50
REPAIR_COOLTIME = 10


# 건축 재료
MATERIALS = 0

#건축물
WALL_WIDTH = 1.6
WALL_HEIGHT = 0.8
WALL_HP = 100

class Engineer:
   

   def create_engineer(start_x, start_y):
        """건축가 플레이어 정보를 만든다. (start_x, start_y)에서 시작"""
        return {
            "job": "engineer",
            "x": start_x,
            "y": start_y,
            "speed": ENGINEER_SPEED,
            "radius": ENGINEER_HITBOX / 2,
            "health": ENGINEER_MAX_HP,
            "materials": MATERIALS,
            #[AI: Claude] 시작
            "current_gun": dict(ENGINEER_GUN),
            #[AI] 끝
            
    }
   
   def create_wall(player):
        """건축가가 만든 벽의 정보"""
        return {
            "wall_x": player["x"] - WALL_WIDTH / 2,
            "wall_y": player["y"] - WALL_HEIGHT / 2,
            "wall_width": WALL_WIDTH,
            "wall_height": WALL_HEIGHT, 
            "wall_hp": WALL_HP  
        }
   def wall_damage(wall, damage):
        """건축가가 만든 벽의 체력을 감소시킨다."""
        wall["wall_hp"] -= damage
        if wall["wall_hp"] < 0:
            wall["wall_hp"] = 0
        return wall["wall_hp"]

   def create_material(player):
        """건축가가 만든 재료의 정보"""
        return {
            "material_x": player["x"],
            "material_y": player["y"],
            "material_radius": 0.2
        }

   #[AI: Claude] 시작
   # [수정] take_materials·skill_engineer 삭제: 아무 데서도 부르지 않았고,
   # skill_engineer는 E키를 안 누르면 UnboundLocalError가 나는 코드였음.
   # 벽 짓기는 G키 build_wall(아래), 재료(돌)는 values["stones"]가 대신함
   #[AI] 끝

   #[AI: Claude] 시작
   def repair_core(game, player, current_time):
        """쿨타임이 지났으면 거점 체력을 REPAIR_HP만큼 올리고 True, 아직이면 False.
        current_time은 게임 시계(초), 최대 체력(C.CORE_HP)은 넘지 않음"""
        # 마지막으로 쓴 뒤 REPAIR_COOLTIME초가 안 지났으면 사용 불가
        if current_time - player["last_repair_time"] < REPAIR_COOLTIME:
            return False
        # 거점 체력 회복 (Game.core_hp), 최대치에서 자름
        game.core_hp = min(C.CORE_HP, game.core_hp + REPAIR_HP)
        player["last_repair_time"] = current_time      # 이번에 쓴 시각 기록
        return True
   #[AI] 끝

 

def move_key_binding(keys):
    move_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
    move_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
    return move_x, move_y

#[AI: Claude] 시작

# [수정] walls(건축가 벽 목록, 각 .pos .hp)를 받아 벽을 통과하지 못하게 함 (없으면 벽 확인 안 함)
def move_player(player, direction_x, direction_y, dt, map_width, map_height, walls=()):
    """방향과 시간(dt, 초)만큼 플레이어를 움직이고 맵 안에 가둔다.

    player에는 "x", "y", "radius", "speed" 키가 있어야 한다 (정찰가·탱커 딕셔너리 형식).
    움직이려 했으면 True, 아무 키도 안 눌렀으면 False를 돌려준다 (걷기 애니메이션 등에 사용).
    """
    # 방향 벡터의 길이: 한 방향이면 1, 대각선이면 약 1.414
    length = math.hypot(direction_x, direction_y)
    if length == 0:
        # 아무 키도 안 눌렀으면 위치를 바꾸지 않음
        return False

    # 길이로 나눠 길이 1로 맞춤 → 대각선으로 가도 한 방향과 같은 속도
    direction_x /= length
    direction_y /= length

    # 마지막 이동 방향 기록 (정찰가 대쉬처럼 "보던 방향"이 필요한 기능이 씀)
    player["last_move_x"] = direction_x
    player["last_move_y"] = direction_y

    # 거리 = 속도 × 시간. 속도는 직업마다 딕셔너리의 "speed" 값을 씀
    # (상점·증강으로 이동속도가 바뀌어도 이 값만 바꾸면 됨)
    # [수정] 증강 doubleup처럼 잠깐 빨라지는 효과는 speed_mul(배율, 없으면 1)로 곱함
    speed = player["speed"] * player.get("speed_mul", 1)
    # [수정] x와 y를 따로 움직임: 벽에 막힌 쪽만 멈추고 다른 쪽은 계속 가서 벽을 따라 미끄러짐
    # (맵 가두기도 try_move 안에서 함)
    try_move(player, direction_x * speed * dt, 0, map_width, map_height, walls)
    try_move(player, 0, direction_y * speed * dt, map_width, map_height, walls)
    return True


def hits_wall(walls, x, y, radius):
    """(x, y)에 있는 반지름 radius인 몸이 부서지지 않은 벽에 닿으면 True"""
    for wall in walls:
        if wall.hp > 0 and is_crash(x, y, radius, wall.pos.x, wall.pos.y, C.WALL_RADIUS):
            return True
    return False


def try_move(player, move_x, move_y, map_width, map_height, walls=()):
    """(move_x, move_y)만큼 옮겨 보고, 벽에 막히면 제자리로 되돌린다. 움직였으면 True.

    원래부터 벽과 겹쳐 있었으면 막지 않음 (벽 안에 갇히지 않고 빠져나올 수 있게.
    몬스터가 거점에 쓰는 shove_monster와 같은 규칙)
    """
    old_x, old_y = player["x"], player["y"]
    player["x"] += move_x
    player["y"] += move_y
    # 맵 밖으로 나가지 않게 가둠 (몸의 가장자리가 경계에 닿을 때까지만)
    clamp_player_to_map(player, map_width, map_height)
    radius = player["radius"]
    if hits_wall(walls, player["x"], player["y"], radius) and not hits_wall(walls, old_x, old_y, radius):
        player["x"], player["y"] = old_x, old_y
        return False
    return True

def clamp_player_to_map(player, map_width, map_height):
    """플레이어 위치를 맵 안(반지름만큼 안쪽)으로 맞춘다. 대쉬·넉백 뒤에도 쓸 수 있음."""
    radius = player["radius"]
    # 작은 쪽 한계는 radius, 큰 쪽 한계는 맵 크기 - radius
    player["x"] = max(radius, min(map_width - radius, player["x"]))
    player["y"] = max(radius, min(map_height - radius, player["y"]))
#[AI] 끝

#[AI: Claude] 시작
# 총알 만들기·움직이기 (단위: 타일, 초) — 방향은 main에서 마우스로 계산해 넘겨줌
def create_bullet(x, y, dx, dy, speed, life):
    """(x, y)에서 방향 (dx, dy)로 날아가는 총알을 만든다."""
    return {
        "x": x,          # 출발점 = 플레이어 위치 (타일)
        "y": y,
        "dx": dx,        # 날아갈 방향 (길이 1)
        "dy": dy,
        "speed": speed,  # 초당 타일
        "life": life,    # 남은 시간(초), 0이 되면 사라짐
    }


def update_bullets(bullets, dt, map_width, map_height):
    """총알을 움직이고, 수명이 끝났거나 맵 밖으로 나간 총알을 뺀 새 목록을 돌려준다."""
    alive = []   # 남길 총알만 담을 새 목록 (돌면서 지우면 건너뛰는 문제를 피함)
    for bullet in bullets:
        # 거리 = 방향 × 속도 × 시간
        bullet["x"] += bullet["dx"] * bullet["speed"] * dt
        bullet["y"] += bullet["dy"] * bullet["speed"] * dt
        # 남은 시간 줄이기
        bullet["life"] -= dt

        # 수명이 남았고 맵 안에 있는 총알만 남김
        if bullet["life"] > 0 and 0 <= bullet["x"] <= map_width and 0 <= bullet["y"] <= map_height:
            alive.append(bullet)
    return alive
#[AI] 끝


#[AI: Claude] 시작
# =====================================================================
# 경험치·증강
# =====================================================================
def add_xp(values, amount):
    """경험치를 더하고, 필요 경험치를 채우면 레벨업. 레벨업했으면 True."""
    values["xp"] += amount
    if values["xp"] >= values["required_xp"]:
        values["xp"] -= values["required_xp"]   # 넘친 경험치는 다음 레벨로 이어짐
        values["level"] += 1
        return True
    return False


def make_augment_offers(character, owned):
    """이 직업의 증강 중 아직 안 가진 것에서 무작위로 카드 몇 장을 고른다. 고를 게 없으면 빈 목록."""
    candidates = []
    for augment in C.AGUMENTS:
        if augment["character"] == character and augment["name"] not in owned:
            candidates.append(augment)
    count = min(C.AUGMENT_CARD_COUNT, len(candidates))
    offers = []
    for augment in random.sample(candidates, count):
        # 증강 창(AugmentPanel)이 그리는 형식: name, description, icon
        offers.append({"name": augment["name"],
                       "description": augment["content"],
                       "icon": C.AUGMENT_ICONS.get(augment["name"])})
    return offers


def choose_augment(owned, player, name):
    """고른 증강을 가진 목록에 넣는다. 효과는 아래 함수들이 has_augment로 확인해서 적용"""
    owned.append(name)
    # [수정] doubleup은 고르는 순간이 아니라 3키 스킬로 바뀜 (use_augment_skill)
    if name == "shield":
        player["shield"] = C.SHIELD_MAX      # 방어막을 가득 채운 채로 시작


def has_augment(owned, name):
    """그 증강을 가지고 있으면 True."""
    return name in owned


# [수정] owned·game도 받음 (방어막 회복, 거점 자동 수리)
def update_augments(owned, player, game, dt):
    """시간이 있는 증강 효과를 매 프레임 줄이고, 끝나면 되돌린다."""
    # 남은 시간·쿨타임 줄이기 (0 밑으로는 안 내려감)
    for key in ("doubleup_left", "invinc_left", "def_base_left", "burst_left", "aug_cd", "grenade_cd", "mine_cd", "boom_cd"):
        player[key] = max(0, player.get(key, 0) - dt)
    if player["doubleup_left"] == 0:
        player["speed_mul"] = 1              # 이동속도 원래대로
    # shield: 방어막이 천천히 다시 참
    if has_augment(owned, "shield"):
        player["shield"] = min(C.SHIELD_MAX, player.get("shield", 0) + C.SHIELD_REGEN * dt)
    # healdrone: 거점 자동 수리
    if has_augment(owned, "healdrone"):
        game.core_hp = min(C.CORE_HP, game.core_hp + C.HEALDRONE_HEAL * dt)


# 3키: 증강 스킬 (직업마다 하나: 탱커 invinc, 건축가 def_base, 정찰가 doubleup)
def use_augment_skill(owned, player):
    """쿨타임이 끝났고 쓸 수 있는 증강이 있으면 발동하고 True"""
    if player.get("aug_cd", 0) > 0:
        return False
    if has_augment(owned, "invinc"):
        player["invinc_left"] = C.AUGMENT_SKILL_KEY_TIME       # 플레이어 무적
    elif has_augment(owned, "def_base"):
        player["def_base_left"] = C.AUGMENT_SKILL_KEY_TIME     # 거점 무적
    elif has_augment(owned, "doubleup"):
        player["doubleup_left"] = C.AUGMENT_SKILL_KEY_TIME     # 이동속도 2배
        player["speed_mul"] = 2
    else:
        return False                                           # 3키로 쓸 증강이 없음
    player["aug_cd"] = C.AUGMENT_SKILL_COOLDOWN
    return True


# grenade(공격가 Q): 조준 방향 앞에서 폭발해 주변 몬스터에게 피해
def throw_grenade(owned, player, game, dx, dy):
    if not has_augment(owned, "grenade") or player.get("grenade_cd", 0) > 0:
        return False
    g = C.GRENADE
    pos = Vector2(player["x"] + dx * g["range"], player["y"] + dy * g["range"])
    # 몬스터 파트의 폭발 함수를 그대로 씀 (플레이어·벽 피해 0, 효과·소리는 자폭병 폭발)
    Mon.explode(game, pos, g["radius"],
                {"player_damage": 0, "monster_damage": g["damage"], "wall_damage": 0},
                "explosion", "suicide")
    player["grenade_cd"] = g["cooldown"]
    return True


# master(건축가 Q): 발밑에 지뢰 설치 (최대 개수까지)
def place_mine(owned, player, game):
    if not has_augment(owned, "master") or player.get("mine_cd", 0) > 0:
        return False
    if len(game.mines) >= C.MINE["max"]:
        return False
    game.mines.append({"x": player["x"], "y": player["y"]})
    player["mine_cd"] = C.MINE["cooldown"]
    return True


# 지뢰: 몬스터가 밟으면 폭발 (update_game이 매 프레임 부름)
def update_mines(game):
    for mine in list(game.mines):
        pos = Vector2(mine["x"], mine["y"])
        for m in game.monsters:
            # is_crash: 지뢰(반지름 trigger)와 몬스터 원이 닿았는지
            if not m.dead and m.can_hit() and is_crash(mine["x"], mine["y"], C.MINE["trigger"], m.pos.x, m.pos.y, m.radius):
                Mon.explode(game, pos, C.MINE["radius"],
                            {"player_damage": 0, "monster_damage": C.MINE["damage"], "wall_damage": 0},
                            "explosion", "suicide")
                game.mines.remove(mine)
                break


# boom(건축가 C키): 깔아 둔 지뢰를 한꺼번에 폭파 (수치는 config BOOM)
def boom_mines(owned, player, game):
    if not has_augment(owned, "boom") or player.get("boom_cd", 0) > 0:
        return False
    if not game.mines:                       # 터뜨릴 지뢰가 없음
        return False
    for mine in game.mines:
        pos = Vector2(mine["x"], mine["y"])
        Mon.explode(game, pos, C.BOOM["radius"],
                    {"player_damage": 0, "monster_damage": C.BOOM["damage"], "wall_damage": 0},
                    "explosion", "suicide")
    game.mines.clear()                       # 반복 중에 지우면 건너뛰므로 다 터뜨린 뒤 한 번에 비움
    player["boom_cd"] = C.BOOM["cooltime"]
    return True


# chargeshot(정찰가 우클릭): 누르는 동안 모으고, 떼는 순간 다 모였으면 True
def update_charge(owned, player, holding, dt):
    if not has_augment(owned, "chargeshot"):
        return False
    if holding:
        player["charge"] = player.get("charge", 0) + dt
        return False
    ready = player.get("charge", 0) >= C.CHARGE_TIME
    player["charge"] = 0                     # 떼면 다시 0부터
    return ready


# 관통탄: 피해 CHARGE_MUL배, 맞아도 안 사라짐 (hit = 이미 맞힌 몬스터, 한 몬스터는 한 번만)
def make_charge_shot(gun, x, y, dx, dy):
    bullet = create_bullet(x, y, dx, dy, 15, 1.0)
    bullet["damage"] = gun["dmg"] * C.CHARGE_MUL
    bullet["pierce"] = True
    bullet["hit"] = []
    return bullet
#[AI] 끝


#[AI: Claude] 시작
# =====================================================================
# 게임 진행: 쉬는 시간 ↔ 웨이브, 몬스터, 승패 (몬스터 파트 MonsterGame에 우리 플레이어를 연결)
# =====================================================================
class PlayerBody:
    """몬스터 코드가 읽는 플레이어 모양: pos(Vector2, 타일), radius"""
    def __init__(self, player):
        self.pos = Vector2(player["x"], player["y"])
        self.radius = player["radius"]


class Game(MonsterGame):
    """한 판의 진행 상태. phase: 쉬는 시간(C.PHASE_SHOP) → 웨이브(C.PHASE_WAVE) → ... → 'win' / 'lose'"""
    def __init__(self, player, values, stage):
        self.player_info = player          # 우리 플레이어 딕셔너리 (x, y, radius, speed)
        self.values = values               # HUD 값. 플레이어 체력은 values["hp"]
        self.player = PlayerBody(player)   # 몬스터 코드용
        self.core_pos = Vector2(C.BASE_CENTER)
        self.core_hp = C.CORE_HP
        self.walls = []                    # 건축가 벽 (나중에 스킬로 추가)
        self.augments = []                 # 가진 증강 (main이 자기 목록으로 바꿔 끼움)
        self.mines = []                    # 설치한 지뢰 {x, y} (증강 master)
        self.init_monsters(stage)          # 고른 스테이지의 웨이브 5개, 첫 쉬는 시간부터 시작

    # ---- 몬스터 코드가 부르는 함수 3개 ----
    def hurt_player(self, amount):
        # [수정] 모든 공격이 여기를 지나므로 피해 관련 증강을 여기서 적용
        p = self.player_info
        if p.get("invinc_left", 0) > 0:                       # invinc: 무적 중
            return
        if has_augment(self.augments, "avoid") and random.random() < C.AVOID_CHANCE:
            return                                            # avoid: 확률로 피함
        if has_augment(self.augments, "reflex"):              # reflex: 받은 피해 일부를 가까운 적에게
            reflect_damage(self, amount * C.REFLEX_RATE)
        if p.get("shield", 0) > 0:                            # shield: 방어막이 먼저 받음
            blocked = min(p["shield"], amount)
            p["shield"] -= blocked
            amount -= blocked
        self.values["hp"] = max(0, self.values["hp"] - amount)

    def push_player(self, v):
        """몬스터에게 밀림. 맵 밖·벽 안으로는 안 밀림"""
        new = self.player.pos + v
        Mon.clamp_to_map(new, self.player.radius)
        if Mon.wall_at(self, new, self.player.radius) is None:
            self.player.pos.update(new)
            self.player_info["x"] = new.x      # 우리 플레이어 딕셔너리도 같은 위치로
            self.player_info["y"] = new.y

    def hurt_core(self, amount):
        if self.player_info.get("def_base_left", 0) > 0:     # def_base: 거점 무적 중
            return
        self.core_hp = max(0, self.core_hp - amount)


# reflex: 플레이어에서 가장 가까운 몬스터에게 피해
def reflect_damage(game, damage):
    targets = [m for m in game.monsters if not m.dead and m.can_hit()]
    if not targets or damage <= 0:
        return
    m = min(targets, key=lambda m: game.player.pos.distance_to(m.pos))
    m.take_damage(game, damage, m.pos - game.player.pos)


# 총알 하나가 몬스터에 맞았는지 (MonsterGame.hit_monsters와 같지만 맞은 몬스터를 돌려줌)
def bullet_hit(game, bullet, damage):
    pos = Vector2(bullet["x"], bullet["y"])
    direction = Vector2(bullet["dx"], bullet["dy"])
    for m in game.monsters:
        if m in bullet.get("hit", []):          # 관통탄이 이미 맞힌 몬스터는 건너뜀
            continue
        if not m.dead and m.can_hit() and Mon.touching(pos, C.MONSTER_BULLET_RADIUS, m.pos, m.radius):
            Mon.sound(game, "bullet", "hit", pos)
            m.take_damage(game, damage, direction)
            if bullet.get("pierce"):
                bullet["hit"].append(m)
            return m
    return None


def update_game(game, bullets, dt):
    """한 프레임 진행. (남은 총알 목록, 이번 프레임에 번 골드)를 돌려준다."""
    # 1) 플레이어가 움직인 위치를 몬스터 쪽에 알려 줌
    game.player.pos.update(game.player_info["x"], game.player_info["y"])
    # 2) 지난 프레임 소리 이벤트를 비우고 웨이브·몬스터 진행 (이번 프레임 소리는 main이 재생)
    game.events.clear()
    game.update_monsters(dt)
    update_mines(game)                       # 지뢰 밟았는지
    game.walls = [w for w in game.walls if w.hp > 0]   # 부서진 벽 치우기
    # 3) 총알 → 몬스터: 맞은 총알은 없어짐
    # [수정] 피해·명중 증강 적용 (giant, vampire, knockback)
    owned = game.augments
    alive = []
    for bullet in bullets:
        damage = bullet["damage"]
        if has_augment(owned, "giant"):                       # giant: 최대 체력 비례 추가 피해
            damage += game.values["max_hp"] * C.GIANT_RATE
        m = bullet_hit(game, bullet, damage)
        if m is None or bullet.get("pierce"):   # [수정] 관통탄은 맞혀도 계속 날아감
            alive.append(bullet)
        if m is None:
            continue
        if has_augment(owned, "vampire"):                     # vampire: 입힌 피해 × VAMPIRE_RATE만큼 회복 (최대 체력까지)
            game.values["hp"] = min(game.values["max_hp"], game.values["hp"] + damage * C.VAMPIRE_RATE)
        if has_augment(owned, "knockback") and not m.is_boss:  # knockback: 총알 방향으로 밀기 (보스 제외)
            game.shove_monster(m, Vector2(bullet["dx"], bullet["dy"]) * C.KNOCKBACK)
    # 4) 죽은 몬스터를 치우고 골드 합계
    gold = game.collect_rewards()
    return alive, gold


def game_result(game, values):
    """'lose' = 플레이어나 거점 체력 0, 'win' = 다섯 웨이브 클리어, 아직이면 None"""
    if values["hp"] <= 0 or game.core_hp <= 0:
        game.phase = "lose"
        return "lose"
    if game.phase == "win":
        return "win"
    return None


def can_open_shop(game):
    """상점은 쉬는 시간에만 (상인 근처가 아니어도 B키로)"""
    return game.phase == C.PHASE_SHOP
#[AI] 끝


#[AI: Claude] 시작
# 벽: 몬스터 코드가 pos(칸 가운데)와 hp를 읽음
class Wall:
    def __init__(self, pos):
        self.pos = pos
        self.hp = C.WALL_HP


def build_wall(game, values, x, y):
    """돌 WALL_COST개로 (x, y)가 있는 칸에 벽. 돌이 모자라거나 이미 벽·거점이 있으면 False"""
    pos = Vector2(int(x) + 0.5, int(y) + 0.5)
    if values["stones"] < C.WALL_COST or any(w.pos == pos for w in game.walls) or Mon.touching_core(game, pos, C.WALL_RADIUS):
        return False
    # [수정] 플레이어 몸과 겹치는 칸에는 못 지음 (플레이어가 벽을 못 지나가게 되어서, 겹치면 벽 안에 끼임)
    p = game.player_info
    if is_crash(pos.x, pos.y, C.WALL_RADIUS, p["x"], p["y"], p["radius"]):
        return False
    values["stones"] -= C.WALL_COST
    game.walls.append(Wall(pos))
    return True
#[AI] 끝


#[AI: Claude] 시작
# 건축가 F키: 돌 줍기. 돌은 맵에 정해진 자리(config PREVIEW_STONE_CELLS)에만 있고, 주우면 사라짐 (새 웨이브에 main이 다시 채움)
def nearest_stone(stones, x, y):
    """(x, y)에서 주울 수 있는 거리(PREVIEW_STONE_RANGE) 안의 가장 가까운 돌 칸. 없으면 None"""
    best = None
    best_distance = C.PREVIEW_STONE_RANGE
    for cell in stones:
        # 돌 그림은 칸 가운데에 있으므로 칸 번호 + 0.5
        distance = math.hypot(x - (cell[0] + 0.5), y - (cell[1] + 0.5))
        if distance <= best_distance:
            best = cell
            best_distance = distance
    return best


def pick_stone(values, stones, x, y):
    """가까운 돌이 있으면 돌 PREVIEW_STONE_GAIN개를 얻고 그 돌을 목록에서 뺀다. 주웠으면 True"""
    cell = nearest_stone(stones, x, y)
    if cell is None:
        return False
    values["stones"] += C.PREVIEW_STONE_GAIN
    stones.remove(cell)
    return True
#[AI] 끝
