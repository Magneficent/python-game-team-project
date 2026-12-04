"""
플레이어 - 이동 / 넉백 / 사격 / 그리기

[임시-플레이어] 이 파일 전체가 몬스터 테스트용 임시 플레이어다 (플레이어 담당 구현 아님).
몬스터가 쓰는 칸: pos, radius, hp, defense, knockback(), puddle_cd
"""
import pygame

from common import (Vec, FIELD, GREEN, WHITE, KNOCKBACK_TIME, Projectile, clamp_to_field, tiles)

# =====================================================================
# 테스트용 값 (기획서에 없는 부분 - 자유롭게 조정)
# =====================================================================
PLAYER_HP, PLAYER_DEF, PLAYER_ATK = 30, 0, 1
PLAYER_SPEED_TILES = 4           # 초당 타일
PLAYER_FIRE_DELAY = 0.2          # 초
PLAYER_BULLET_RANGE = 14         # 탄환 사거리(타일)


class Player:
    def __init__(self):
        self.pos = Vec(FIELD.centerx - tiles(4), FIELD.centery)   # 거점(맵 중앙) 왼쪽에서 시작
        self.radius = tiles(0.35)
        self.hp = PLAYER_HP
        self.defense = PLAYER_DEF
        self.atk = PLAYER_ATK
        self.fire_t = 0.0
        self.kb_vel = Vec()
        self.kb_t = 0.0
        self.puddle_cd = 0.0     # 장판 피해 중첩 방지용 타이머

    def knockback(self, direction, dist_tiles):
        if direction.length_squared() == 0:
            return
        self.kb_vel = direction.normalize() * tiles(dist_tiles) / KNOCKBACK_TIME
        self.kb_t = KNOCKBACK_TIME

    def update(self, dt, keys):
        self.fire_t = max(0.0, self.fire_t - dt)
        self.puddle_cd = max(0.0, self.puddle_cd - dt)
        if self.kb_t > 0:
            self.pos += self.kb_vel * dt
            self.kb_t -= dt
        else:
            move = Vec(keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
            if move.length_squared():
                self.pos += move.normalize() * tiles(PLAYER_SPEED_TILES) * dt
        clamp_to_field(self.pos, self.radius)

    def shoot(self, mouse):
        """마우스 방향으로 탄환 1발. 쏠 수 없으면 None"""
        aim = Vec(mouse) - self.pos
        if self.fire_t > 0 or not aim.length_squared():
            return None
        self.fire_t = PLAYER_FIRE_DELAY
        return Projectile(self.pos, aim, tiles(PLAYER_BULLET_RANGE), self.atk, "monster", GREEN, 4)

    def draw(self, surf):
        pygame.draw.circle(surf, GREEN, self.pos, self.radius)
        pygame.draw.circle(surf, WHITE, self.pos, self.radius, 2)
