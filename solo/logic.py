import pygame
import math

# 정찰가 기본 능력치
PLAYER_HITBOX = 36
PLAYER_SPEED = 275
PLAYER_MAX_HP = 80
VISION_RADIUS = 300

# 대쉬 설정
dash_distance = 100
dash_cooldown = 7.0

#35까지 AI사용
def create_scout(WIDTH, HEIGHT):
    """정찰가 플레이어 정보를 만든다."""
    return {
        "job": "scout",
        "x": WIDTH // 2,
        "y": HEIGHT - 100,
        "speed": PLAYER_SPEED,
        "radius": PLAYER_HITBOX // 2,
        "health": PLAYER_MAX_HP,
        "max_health": PLAYER_MAX_HP,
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
    #42까지 ai사용
        move_x /= move_length
        move_y /= move_length
        player["last_move_x"] = move_x
        player["last_move_y"] = move_y

    player["x"] += move_x * player["speed"] * dt
    player["y"] += move_y * player["speed"] * dt
#54까지 ai사용
    radius = player["radius"]
    player["x"] = max(radius, min(WIDTH - radius, player["x"]))
    player["y"] = max(radius, min(HEIGHT - radius, player["y"]))

def scout_dash(player, current_time, WIDTH, HEIGHT):
    """정찰가가 마지막 이동 방향으로 대쉬한다."""
    if current_time - player["last_dash_time"] < dash_cooldown:
        return False

    player["x"] += player["last_move_x"] * dash_distance
    player["y"] += player["last_move_y"] * dash_distance
    #65까지 AI사용
    player["last_dash_time"] = current_time

    radius = player["radius"]
    player["x"] = max(radius, min(WIDTH - radius, player["x"]))
    player["y"] = max(radius, min(HEIGHT - radius, player["y"]))

    return True

# 탱커 기본 능력치
TANKER_SPEED = 200
TANKER_MAX_HP = 180
TANKER_DAMAGE_REDUCTION = 0.2
TANKER_RADIUS = 20

# 탱커 도발 스킬 설정
TAUNT_KEY = pygame.K_q
TAUNT_DURATION = 3.0
TAUNT_COOLDOWN = 8.0
TAUNT_RADIUS = 250

#AI사용 102까지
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

    player["x"] =player["x"] + move_x * player["speed"] * dt
    player["y"] =player["y"] + move_y * player["speed"] * dt
#143까지 ai사용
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