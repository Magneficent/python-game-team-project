"""
공통 모듈 - 기획서 단위 / 공통 규칙 / 색상 / 유틸 / 투사체
(main.py, player.py, monster.py가 모두 쓰는 것만 모아둠. 순환 import 방지용)
"""
import math

import pygame

Vec = pygame.Vector2

# =====================================================================
# 1. 기획서 단위 / 공통 규칙
# =====================================================================
TILE = 32                        # 1타일 = 32px (맵을 키우면서 화면에 들어가도록 40 -> 32)
COLS, ROWS = 40, 26              # 맵 크기(타일). 창 크기 = 1280 x 896 (정보창 포함)
HUD_H = 64                       # 상단 정보창 높이(px)
W, H = COLS * TILE, ROWS * TILE + HUD_H
FIELD = pygame.Rect(0, HUD_H, COLS * TILE, ROWS * TILE)
FPS = 60


def tiles(n):
    """타일 수 -> px  (1rng = 1타일)"""
    return n * TILE


def spd_px(spd):
    """spd -> 초당 px  (1spd = 1초당 0.5타일)"""
    return spd * 0.5 * TILE


def calc_damage(atk, defense):
    """임시 규칙 피해 공식: atk × (1 - def/(def+10))"""
    return atk * (1 - defense / (defense + 10))


# =====================================================================
# 2. 테스트용 공통 값 (기획서에 없는 부분 - 자유롭게 조정)
# =====================================================================
BULLET_SPEED_TILES = 10          # 직선 탄환 속도(초당 타일)
LOB_FLIGHT_TIME = 1.0            # 포물선 공격 비행 시간(초)
KNOCKBACK_TIME = 0.25            # 넉백이 진행되는 시간(초)

# 색상
WHITE = (240, 240, 240)
BLACK = (15, 15, 20)
GREY = (120, 120, 120)
RED = (220, 60, 60)
ORANGE = (240, 150, 40)
YELLOW = (250, 220, 70)
GREEN = (80, 200, 100)
BLUE = (70, 140, 230)
PURPLE = (160, 90, 220)
BG = (34, 38, 46)
GRID = (44, 49, 59)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def clamp_to_field(pos, r):
    pos.x = clamp(pos.x, FIELD.left + r, FIELD.right - r)
    pos.y = clamp(pos.y, FIELD.top + r, FIELD.bottom - r)


def circle_hits_rect(center, radius, rect):
    nx = clamp(center.x, rect.left, rect.right)
    ny = clamp(center.y, rect.top, rect.bottom)
    return center.distance_to((nx, ny)) <= radius


def fmt(n):
    return f"{n:.2f}".rstrip("0").rstrip(".")


# =====================================================================
# 3. 투사체 (플레이어 / 몬스터 공용)
# =====================================================================
class Projectile:
    """직선 탄환. hits = 'player' | 'base' | 'monster' | 'structure'"""

    def __init__(self, pos, direction, max_dist, atk, hits, color, radius=4):
        self.pos = Vec(pos)
        self.vel = direction.normalize() * tiles(BULLET_SPEED_TILES)
        self.max_dist = max_dist
        self.travelled = 0.0
        self.atk = atk
        self.hits = hits
        self.color = color
        self.radius = radius
        self.dead = False

    def update(self, dt):
        step = self.vel * dt
        self.pos += step
        self.travelled += step.length()
        if self.travelled >= self.max_dist or not FIELD.collidepoint(self.pos):
            self.dead = True


class Shell:
    """포물선 공격. kind = 'blast'(포격형) | 'puddle'(장판형)"""

    def __init__(self, start, target, atk, radius, kind):
        self.start = Vec(start)
        self.target = Vec(target)
        self.atk = atk
        self.radius = radius
        self.kind = kind
        self.t = 0.0
        self.landed = False
        self.owner = None            # 쏜 몬스터 (장판 수치 참조용)

    def update(self, dt):
        self.t += dt
        if self.t >= LOB_FLIGHT_TIME:
            self.landed = True

    def draw_pos(self):
        k = min(self.t / LOB_FLIGHT_TIME, 1.0)
        p = self.start.lerp(self.target, k)
        return Vec(p.x, p.y - math.sin(math.pi * k) * tiles(1.5))
