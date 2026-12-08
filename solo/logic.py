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

