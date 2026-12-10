import pygame
import math

# 정찰가 기본 능력치
PLAYER_HITBOX = 36
PLAYER_SPEED = 275
PLAYER_MAX_HP = 80
VISION_RADIUS = 300

# 대쉬 설정
dash_distance = 100
dash_cooldown = 7000  # 밀리초

#36까지 AI사용
def create_scout(WIDTH, HEIGHT):
    """정찰가 플레이어 정보를 만든다."""
    return {
        "job": "scout",
        "player_x": WIDTH // 2,
        "player_y": HEIGHT - 100,
        "player_radius": PLAYER_HITBOX // 2,
        "player_health": PLAYER_MAX_HP,
        "vision_radius": VISION_RADIUS,
        "last_move_x": 0,
        "last_move_y": -1,
        "last_dash_time": -dash_cooldown,
    }

def move_scout(player, keys, dt, WIDTH, HEIGHT):
    """WASD 이동, 대각선 속도 보정, 화면 경계 제한."""
    move_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
    move_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])

    move_length = math.hypot(move_x, move_y)

    if move_length > 0:
        move_x /= move_length
        move_y /= move_length
#41까지 AI사용
        player["last_move_x"] = move_x
        player["last_move_y"] = move_y

    player["player_x"] = player["player_x"] + move_x * PLAYER_SPEED * dt
    player["player_y"] = player["player_y"] + move_y * PLAYER_SPEED * dt
#57까지 AI사용
    radius = player["player_radius"]
    player["player_x"] = max(
        radius, min(WIDTH - radius, player["player_x"])
    )
    player["player_y"] = max(
        radius, min(HEIGHT - radius, player["player_y"])
    )

def scout_dash(player, current_time, WIDTH, HEIGHT):
    """스페이스 입력 때 호출할 정찰가 대쉬 기능."""
    if current_time - player["last_dash_time"] < dash_cooldown:
        return False

    player["player_x"] = player["player_x"] + player["last_move_x"] * dash_distance
    player["player_y"] = player["player_y"] + player["last_move_y"] * dash_distance
    #72까지 AI사용
    player["last_dash_time"] = current_time

    radius = player["player_radius"]
    player["player_x"] = max(
        radius, min(WIDTH - radius, player["player_x"])
    )
    player["player_y"] = max(
        radius, min(HEIGHT - radius, player["player_y"])
    )

    return True

import math
import pygame

# 탱커 기본 능력치
TANKER_SPEED = 200
TANKER_MAX_HP = 180
TANKER_DAMAGE_REDUCTION = 0.8
TANKER_RADIUS = 20

# 탱커 도발 스킬 설정
TAUNT_KEY = pygame.K_q
TAUNT_DURATION = 3.0
TAUNT_COOLDOWN = 8.0
TAUNT_RADIUS = 250

#AI사용 66까지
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
        "damage_reduction": TANKER_DAMAGE_REDUCTION,
        "taunt_ready_time": 0,
    }

def move_tanker(player, keys, dt, screen_width, screen_height):
    """WASD로 탱커를 이동시키고 화면 안에 가둔다."""
    move_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
    move_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])

    move_length = math.hypot(move_x, move_y)
    if move_length > 0:
        move_x /= move_length
        move_y /= move_length

    player["x"] += move_x * player["speed"] * dt
    player["y"] += move_y * player["speed"] * dt

    radius = player["radius"]
    player["x"] = max(radius, min(screen_width - radius, player["x"]))
    player["y"] = max(radius, min(screen_height - radius, player["y"]))

def tanker_take_damage(player, damage):
    """탱커의 피해 감소를 적용한다."""
    actual_damage = damage * (1 - player["damage_reduction"])
    player["health"] = max(0, player["health"] - actual_damage)
    return player["health"]

def use_tanker_taunt(player, enemies, current_time):
    """Q 스킬: 주변 적이 일정 시간 탱커를 목표로 삼게 한다.

    current_time은 초 단위 시간이다.
    """
    if current_time < player["taunt_ready_time"]:
        return False

    for enemy in enemies:
        distance = math.hypot(
            enemy["x"] - player["x"],
            enemy["y"] - player["y"]
        )
        if distance < TAUNT_RADIUS:
            #AI사용(81까지)
            enemy["target"] = player
            enemy["taunted_until"] = current_time + TAUNT_DURATION

    player["taunt_ready_time"] = current_time + TAUNT_COOLDOWN
    return True

def enemy_is_taunted(enemy, current_time):
    """적이 현재 도발 상태인지 확인한다."""
    return (
        enemy.get("taunted_until", 0) > current_time
        and enemy.get("target") is not None
    )

# 공격가 기본 능력치
ATTACKER_HITBOX = 36
ATTACKER_SPEED = 200
ATTACKER_MAX_HP = 100
ATTACKER_GUN1 = 
ATTACKER_GUN2 = 

class Attacker:
   def create_attacker(width, height):
        """공격가 플레이어 정보를 만든다."""
        return {
            "job": "attacker",
            "player_x": width // 2,
            "player_y": height - 100,
            "player_radius": ATTACKER_HITBOX // 2,
            "player_health": ATTACKER_MAX_HP,
            "gun1": ATTACKER_GUN1,
            "gun2": ATTACKER_GUN2,
            "current_gun": ATTACKER_GUN1,
    }

   def attacker_crash(player, enemy):
    """공격가와 적의 충돌 여부를 확인한다."""
    #AI 시작
    dx = player["player_x"] - enemy["x"]
    dy = player["player_y"] - enemy["y"]

    distance = math.hypot(dx, dy)

    if distance <= player["player_radius"] + enemy["radius"]:
        return True

    return False
    #AI 끝
   def take_heal(player, heal):
        """공격가의 체력을 증가시킨다."""
        new_health = player["player_health"] + heal
        player["player_health"] = max(0, min(ATTACKER_MAX_HP, new_health))
        return player["player_health"]

   def take_damage(player, damage):
        """공격가의 데미지를 계산한다."""
        new_health = player["player_health"] - damage
        player["player_health"] = max(0, min(ATTACKER_MAX_HP, new_health))
        return player["player_health"]

   def move_attacker(player, keys, dt, width, height):
        """WASD 이동, 대각선 속도 보정, 화면 경계 제한."""
        move_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        move_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
        #AI 시작
        move_length = math.hypot(move_x, move_y)

        if move_length > 0:
            move_x /= move_length
            move_y /= move_length

        player["player_x"] += move_x * ATTACKER_SPEED * dt
        player["player_y"] += move_y * ATTACKER_SPEED * dt

        radius = player["player_radius"]
        player["player_x"] = max(
            radius, min(width - radius, player["player_x"])
        )
        player["player_y"] = max(
            radius, min(height - radius, player["player_y"])
        )
        #AI 끝
   def skill_attacker(player, keys):
        """공격가가 무기을 변경합니다."""
        
        if int(keys[pygame.K_1]) == 1:
             player["current_gun"] = player["gun1"]
        if int(keys[pygame.K_2]) == 1:
             player["current_gun"] = player["gun2"]

        return player["current_gun"]

# 건축가 기본 능력치
ARCHITECT_HITBOX = 36
ARCHITECT_SPEED = 200
ARCHITECT_MAX_HP = 100

# 건축 재료
MATERIALS = 0

#건축물
WALL_WIDTH = 80
WALL_HEIGHT = 40
WALL_HP = 100

class Architect:
   
   def create_architect(width, height):
        """건축가 플레이어 정보를 만든다."""
        return {
            "job": "architect",
            "player_x": width // 2,
            "player_y": height - 100,
            "player_radius": ARCHITECT_HITBOX // 2,
            "player_health": ARCHITECT_MAX_HP,
            "materials": MATERIALS,
            
    }
   
   def create_wall(player):
        """건축가가 만든 벽의 정보"""
        return {
            "wall_x": player["player_x"] - WALL_WIDTH // 2,
            "wall_y": player["player_y"] - WALL_HEIGHT // 2,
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
            "material_x": player["player_x"],
            "material_y": player["player_y"],
            "material_radius": 10
        }

   def architect_crash(player, enemy):
       """건축가와 적의 충돌 여부를 확인한다."""
        #AI 시작
       dx = player["player_x"] - enemy["x"]
       dy = player["player_y"] - enemy["y"]
   
       distance = math.hypot(dx, dy)
   
       if distance <= player["player_radius"] + enemy["radius"]:
           return True
   
       return False
        #AI 끝
   def take_heal(player, heal):
        """건축가의 체력을 증가시킨다."""
        new_health = player["player_health"] + heal
        player["player_health"] = max(0, min(ARCHITECT_MAX_HP, new_health))
        return player["player_health"]

   def take_damage(player, damage):
        """건축가의 데미지를 계산한다."""
        new_health = player["player_health"] - damage
        player["player_health"] = max(0, min(ARCHITECT_MAX_HP, new_health))
        return player["player_health"]

   def move_architect(player, keys, dt, width, height):
        """WASD 이동, 대각선 속도 보정, 화면 경계 제한."""
        move_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        move_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
        #AI 시작
        move_length = math.hypot(move_x, move_y)

        if move_length > 0:
            move_x /= move_length
            move_y /= move_length

        player["player_x"] += move_x * ARCHITECT_SPEED * dt
        player["player_y"] += move_y * ARCHITECT_SPEED * dt

        radius = player["player_radius"]
        player["player_x"] = max(
            radius, min(width - radius, player["player_x"])
        )
        player["player_y"] = max(
            radius, min(height - radius, player["player_y"])
        )
        #AI 끝
   def architect_material_crash(player, material):
       """건축가와 재료의 충돌 여부를 확인한다."""
   
       dx = player["player_x"] - material["material_x"]
       dy = player["player_y"] - material["material_y"]
   
       distance = math.hypot(dx, dy)
   
       if distance <= player["player_radius"] + material["material_radius"]:
           
           return True
   
       return False

   def take_materials(player, material):
        """건축가의 재료를 증가시킨다."""
        if Architect.architect_material_crash(player, material)==True:
            player["materials"] += 1
            return True
        
        return player["materials"] and False

   def skill_architect(player, keys):
        """건축가가 건물을 설치합니다."""
        if int(keys[pygame.K_e]) == 1 and player["materials"] >= 5:
            wall=Architect.create_wall(player)
            player["materials"] -= 5
        return player["materials"] and wall and False

   def AI():
        """이 함수는 지워주세요(주석만 쓰면 안 들어가서)"""
        pass