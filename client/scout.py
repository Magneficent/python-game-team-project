import pygame
import math

pygame.init()

# 화면 설정
WIDTH = 1200
HEIGHT = 900

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("정찰가 플레이")

# 플레이어 설정
PLAYER_HITBOX = 36
PLAYER_SPEED = 260
PLAYER_MAX_HP = 100

#AI사용(34까지)
player_x = WIDTH // 2
player_y = HEIGHT - 100
player_radius = PLAYER_HITBOX // 2
player_health = PLAYER_MAX_HP

# 정찰가의 넓은 시야
vision_radius = 400

# 대쉬 설정
dash_distance = 100
dash_cooldown = 1000  # 밀리초
last_dash_time = -dash_cooldown

# 마지막 이동 방향
last_move_x = 0
last_move_y = -1

# 총알 설정
FIRE_RATE = 0.18          # 발사 간격, 초
BULLET_SPEED = 620        # 초당 픽셀
BULLET_LIFE_TIME = 2.0    # 초
BULLET_DAMAGE = 10

#AI사용
bullets = []
last_shot_time = 0

clock = pygame.time.Clock()
running = True

while running:
    # dt는 초 단위
    dt = clock.tick(60) / 1000
    current_time = pygame.time.get_ticks()

    # 창 닫기와 대쉬 입력 처리
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            if current_time - last_dash_time >= dash_cooldown:
                player_x += last_move_x * dash_distance
                player_y += last_move_y * dash_distance
                last_dash_time = current_time

    # WASD 이동
    keys = pygame.key.get_pressed()

    move_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
    move_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])

    # 대각선 이동 속도 조정
    move_length = math.hypot(move_x, move_y)

    if move_length > 0:
        move_x /= move_length
        move_y /= move_length

        last_move_x = move_x
        last_move_y = move_y

    player_x += move_x * PLAYER_SPEED * dt
    player_y += move_y * PLAYER_SPEED * dt

    # 화면 밖으로 나가지 않게 제한
    player_x = max(player_radius, min(WIDTH - player_radius, player_x))
    player_y = max(player_radius, min(HEIGHT - player_radius, player_y))

    # 마우스 방향으로 조준
    mouse_x, mouse_y = pygame.mouse.get_pos()
    aim_x = mouse_x - player_x
    aim_y = mouse_y - player_y
    aim_length = math.hypot(aim_x, aim_y)

    # 마우스 왼쪽 버튼을 누르면 연속 발사
    mouse_buttons = pygame.mouse.get_pressed()

    if mouse_buttons[0] and aim_length > 0:
        fire_interval_ms = FIRE_RATE * 1000

        if current_time - last_shot_time >= fire_interval_ms:
            direction_x = aim_x / aim_length
            direction_y = aim_y / aim_length

            bullets.append({
                "x": player_x + direction_x * player_radius,
                "y": player_y + direction_y * player_radius,
                "dx": direction_x,
                "dy": direction_y,
                "life": BULLET_LIFE_TIME
            })

            last_shot_time = current_time

    # 총알 이동 및 수명 감소
    for bullet in bullets:
        bullet["x"] += bullet["dx"] * BULLET_SPEED * dt
        bullet["y"] += bullet["dy"] * BULLET_SPEED * dt
        bullet["life"] -= dt

    # 수명이 남아 있고 화면 안에 있는 총알만 유지
    bullets = [
        bullet for bullet in bullets
        if bullet["life"] > 0
        and 0 <= bullet["x"] <= WIDTH
        and 0 <= bullet["y"] <= HEIGHT
    ]

    # 화면 그리기
    screen.fill((35, 35, 35))

    # 넓은 시야 표시
    pygame.draw.circle(
        screen,
        (70, 70, 90),
        (int(player_x), int(player_y)),
        vision_radius,
        1
    )

    # 총구 표시
    if aim_length > 0:
        direction_x = aim_x / aim_length
        direction_y = aim_y / aim_length

        gun_end = (
            int(player_x + direction_x * 38),
            int(player_y + direction_y * 38)
        )

        pygame.draw.line(
            screen,
            (180, 180, 180),
            (int(player_x), int(player_y)),
            gun_end,
            8
        )

    # 총알 표시
    for bullet in bullets:
        pygame.draw.circle(
            screen,
            (255, 220, 50),
            (int(bullet["x"]), int(bullet["y"])),
            5
        )

    # 플레이어 표시
    pygame.draw.circle(
        screen,
        (50, 150, 255),
        (int(player_x), int(player_y)),
        player_radius
    )

    pygame.display.flip()

pygame.quit()