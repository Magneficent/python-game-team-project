"""
몬스터(좀비) - '몬스터 기획.txt' 기준 일반 몬스터 12종 + 보스(강화 수송형, 독성 둥지, 철갑 파쇄자)
(도발은 추후 구현. 따로 적히지 않은 스탯은 임시 규칙대로 모두 1, HP 등 기획에 없는 값은 임시값)

몬스터는 self.game(main.Game)을 통해 거점/플레이어/구조물에 접근한다.
python monster.py  -> 모든 몬스터 스탯을 표로 출력
"""
import functools
import random
from dataclasses import dataclass

import pygame

from common import (Vec, TILE, FIELD, RED, ORANGE, WHITE, YELLOW, GRID, KNOCKBACK_TIME,
                    Projectile, Shell, calc_damage, circle_hits_rect, clamp, clamp_to_field,
                    fmt, spd_px, tiles)

DEATH_ANIM_TIME = 0.4            # 사망 모션 시간(초). 끝나면 시체는 바로 사라짐


@dataclass(frozen=True)
class Stats:
    """몬스터 기본 스탯 (통합 규칙 단위)"""
    hp: float          # 체력
    atk: float         # 공격력
    aspd: float        # 공격속도 (1초당 공격 횟수)
    defense: float     # 방어력 (def는 파이썬 예약어라 defense)
    spd: float         # 이동속도 (1spd = 1초당 0.5타일)
    rng: float         # 공격사거리 (1rng = 1타일)


class Monster:
    """
    모든 몬스터의 공통 로직.
    새 몬스터는 아래 '정보 / 스탯 / 특수 수치' 블록만 채우고, 필요한 행동만 덮어쓴다.
    """
    # ---- 정보 ----
    NAME = "몬스터"
    LABEL = "?"                  # 머리 위 표시 이름
    TARGET = "base"              # 'base'(거점 공격) | 'player'(플레이어 공격)
    RANGED = False               # 원거리 여부
    COLOR = RED
    RADIUS_TILES = 0.35          # 몸 크기(타일)
    HEAVY = False                # True면 다른 몬스터/구조물에 밀리지 않음(보스)

    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=1)
    IMMUNE = frozenset()         # 무시하는 상태이상: 'slow' | 'knockback' | 'stun' | 'taunt'

    def __init__(self, game, pos):
        self.game = game
        self.pos = Vec(pos)
        self.radius = tiles(self.RADIUS_TILES)
        s = self.STATS
        self.hp = s.hp
        self.atk = s.atk
        self.aspd = s.aspd
        self.defense = s.defense
        self.spd = s.spd
        self.rng = s.rng

        self.attack_timer = 1 / self.aspd   # 등장 직후 바로 공격 가능
        self.dying = False
        self.death_t = 0.0
        self.remove = False

        self.stun_t = 0.0
        self.slow_t = 0.0
        self.slow_mul = 1.0
        self.kb_vel = Vec()
        self.kb_t = 0.0
        self.blocked_by = None       # 이동을 막고 있는 구조물

    # ---------- 대상 ----------
    def target_point(self):
        if self.TARGET == "base":
            return self.game.base.nearest_point(self.pos)
        return Vec(self.game.player.pos)

    def dist_to_target(self):
        return self.pos.distance_to(self.target_point())

    # ---------- 상태이상 (저지 불가 처리) ----------
    def _immune(self, kind):
        if kind in self.IMMUNE:
            self.game.text(self.pos, "저지 불가", YELLOW)
            return True
        return False

    def apply_stun(self, duration):
        if not self._immune("stun"):
            self.stun_t = max(self.stun_t, duration)

    def apply_slow(self, mul, duration):
        if not self._immune("slow"):
            self.slow_mul, self.slow_t = mul, max(self.slow_t, duration)

    def apply_knockback(self, direction, dist_tiles):
        if direction.length_squared() == 0 or self._immune("knockback"):
            return
        self.kb_vel = direction.normalize() * tiles(dist_tiles) / KNOCKBACK_TIME
        self.kb_t = KNOCKBACK_TIME

    def can_be_taunted(self):
        """도발은 기획 보류 - 면역 여부만 제공"""
        return "taunt" not in self.IMMUNE

    # ---------- 피해 / 사망 ----------
    def hit_test(self, pr):
        """플레이어 탄환 pr이 이 몬스터에 맞았는지"""
        return pr.pos.distance_to(self.pos) <= self.radius + pr.radius

    def on_projectile_hit(self, pr):
        self.take_damage(pr.atk)

    def take_damage(self, atk, src_pos=None):
        """src_pos = 피해가 날아온 위치 (방향별 방어력을 쓰는 몬스터용, 없으면 None)"""
        if self.dying or self.remove:
            return
        self.lose_hp(calc_damage(atk, self.defense))

    def lose_hp(self, dmg):
        """방어력 계산이 끝난 피해를 체력에서 뺀다"""
        if self.dying or self.remove:
            return
        self.hp -= dmg
        self.game.text(self.pos, f"-{fmt(dmg)}", WHITE)
        if self.hp <= 1e-9:
            self.dying = True
            self.on_death()

    def on_death(self):
        pass

    # ---------- 갱신 ----------
    def update(self, dt):
        if self.dying:
            self.death_t += dt
            if self.death_t >= DEATH_ANIM_TIME:
                self.remove = True       # 사망 모션 후 시체 즉시 제거
            return
        self.attack_timer += dt
        self.tick(dt)
        if self.kb_t > 0:
            self.pos += self.kb_vel * dt
            self.kb_t -= dt
        elif self.stun_t > 0:
            self.stun_t -= dt
        else:
            self.slow_t = max(0.0, self.slow_t - dt)
            self.act(dt)
        clamp_to_field(self.pos, self.radius)

    def tick(self, dt):
        """상태와 상관없이 매 프레임 흐르는 타이머용"""

    def speed(self):
        return spd_px(self.spd) * (self.slow_mul if self.slow_t > 0 else 1.0)

    def move_toward(self, point, dt, stop_at=0.0):
        d = point - self.pos
        dist = d.length()
        travel = min(self.speed() * dt, max(0.0, dist - stop_at))
        if dist <= 1e-6 or travel <= 0:
            return
        if self.RANGED:
            # 원거리: 갈 길을 막는 구조물이 사거리에 들어오면 최대 rng에서 멈추고 공격
            s = self.structure_ahead(self.pos + d / dist * max(0.0, dist - stop_at))
            if s:
                self.blocked_by = s
                self.on_blocked(s)
                return
        new_pos = self.pos + d / dist * travel
        s = self.game.blocking_structure(new_pos, self.radius)
        if s:
            self.blocked_by = s
            self.on_blocked(s)
        else:
            self.blocked_by = None
            self.pos = new_pos

    def structure_ahead(self, end):
        """현재 위치 -> end 까지 몸이 지나갈 경로를 막는 구조물 중
        사거리(rng) 안에 들어온 가장 가까운 것 (없으면 None)"""
        a = (round(self.pos.x), round(self.pos.y))
        b = (round(end.x), round(end.y))
        if a == b:
            return None
        grow = 2 * round(self.radius)
        best, best_d = None, tiles(self.rng)
        for s in self.game.structures.values():
            if not s.rect.inflate(grow, grow).clipline(a, b):
                continue
            r = s.rect
            near = Vec(clamp(self.pos.x, r.left, r.right), clamp(self.pos.y, r.top, r.bottom))
            d = self.pos.distance_to(near)
            if d <= best_d:
                best, best_d = s, d
        return best

    # ---------- 구조물에 막혔을 때 ----------
    def on_blocked(self, s):
        """이동이 구조물에 막히면 그 구조물을 공격해서 부순다"""
        if self.attack_timer >= 1 / self.aspd:
            self.attack_timer = 0.0
            self.attack_structure(s)

    def attack_structure(self, s):
        if self.RANGED:
            self.game.projectiles.append(Projectile(
                self.pos, Vec(s.rect.center) - self.pos, tiles(self.rng + 3), self.atk,
                "structure", self.COLOR))
        else:
            self.game.hit_structure(s, self.atk)

    def act(self, dt):
        """기본 행동: 사거리 밖이면 접근, 안이면 정지 후 공격"""
        rng_px = tiles(self.rng)
        if self.dist_to_target() > rng_px:
            self.move_toward(self.target_point(), dt, rng_px)
        elif self.attack_timer >= 1 / self.aspd:
            self.attack_timer = 0.0
            self.attack()

    def attack(self):
        target = self.target_point()
        if self.RANGED:
            self.game.projectiles.append(Projectile(
                self.pos, target - self.pos, tiles(self.rng + 3), self.atk,
                self.TARGET, self.COLOR))
        elif self.TARGET == "base":
            self.game.hit_base(self.atk, target)
        else:
            self.game.hit_player(self.atk)

    # ---------- 그리기 ----------
    def draw(self, surf, font, show_range):
        r = self.radius
        color = self.COLOR
        if self.dying:
            k = 1 - self.death_t / DEATH_ANIM_TIME
            r = max(2, r * k)
            color = tuple(int(c * 0.4 + 60) for c in self.COLOR)
        if show_range and not self.dying:
            pygame.draw.circle(surf, GRID if self.TARGET == "base" else (50, 60, 80),
                               self.pos, tiles(self.rng), 1)
        pygame.draw.circle(surf, color, self.pos, r)
        if self.RANGED:
            pygame.draw.circle(surf, WHITE, self.pos, r, 2)
        if self.dying:
            return
        if self.stun_t > 0:
            pygame.draw.circle(surf, YELLOW, self.pos, r + 4, 2)
        self.draw_extra(surf)
        img = font.render(self.LABEL, True, WHITE)
        surf.blit(img, img.get_rect(center=(self.pos.x, self.pos.y - r - 9)))

    def draw_extra(self, surf):
        pass


# ---------------- 거점 공격 / 근거리 ----------------
class MeleeBaseBasic(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "거점 근거리 기본형", "기본", (200, 70, 60)
    TARGET, RANGED = "base", False
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=1)
    IMMUNE = frozenset({"taunt"})   # 거점 공격 몬스터는 도발 무시


class Armored(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "장갑형", "장갑", (150, 40, 40)
    TARGET, RANGED = "base", False
    RADIUS_TILES = 0.42
    # ---- 스탯 ----
    STATS = Stats(hp=10, atk=1, aspd=1, defense=5, spd=1, rng=1)
    IMMUNE = frozenset({"slow", "knockback", "stun", "taunt"})   # 저지 불가


class Transport(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "수송형", "수송", (230, 110, 50)
    TARGET, RANGED = "base", False
    RADIUS_TILES = 0.45
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=5, rng=1)
    IMMUNE = frozenset({"taunt"})   # 거점 공격 몬스터는 도발 무시
    # ---- 특수 수치 ----
    ARRIVAL_ATK = 10             # 거점/구조물 도달 시 큰 피해
    SPAWN_TYPE = MeleeBaseBasic  # 스폰하는 몬스터
    SPAWN_COUNT = 5              # 스폰 수

    def spawn_children(self):
        for _ in range(self.SPAWN_COUNT):
            offset = Vec(random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6)) * TILE
            self.game.pending_spawns.append((self.SPAWN_TYPE, self.pos + offset))

    def act(self, dt):
        # 거점(또는 구조물)에 도달하기 전까지는 공격하지 않음
        if self.dist_to_target() <= self.radius:
            self.game.hit_base(self.ARRIVAL_ATK, self.target_point())
            self.spawn_children()
            self.remove = True       # 피해를 주고 사라짐
        else:
            self.move_toward(self.target_point(), dt)

    def on_blocked(self, s):
        """구조물에 도달해도 거점과 같은 로직: 큰 피해 후 사라지고 5마리 스폰"""
        self.game.hit_structure(s, self.ARRIVAL_ATK)
        self.spawn_children()
        self.remove = True

    def on_death(self):
        self.spawn_children()


# ---------------- 거점 공격 / 원거리 ----------------
class RangedBaseBasic(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "거점 원거리 기본형", "원기본", (210, 90, 90)
    TARGET, RANGED = "base", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=5)
    IMMUNE = frozenset({"taunt"})   # 거점 공격 몬스터는 도발 무시


class Artillery(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "포격형", "포격", (240, 170, 60)
    TARGET, RANGED = "base", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=8)
    IMMUNE = frozenset({"taunt"})   # 거점 공격 몬스터는 도발 무시
    # ---- 특수 수치 ----
    BLAST_RADIUS = 2             # 범위 피해 반경(타일)

    def attack(self):
        self.game.shells.append(Shell(self.pos, self.target_point(), self.atk,
                                      tiles(self.BLAST_RADIUS), "blast"))

    def attack_structure(self, s):
        self.game.shells.append(Shell(self.pos, Vec(s.rect.center), self.atk,
                                      tiles(self.BLAST_RADIUS), "blast"))


class Sniper(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "저격형", "저격", (250, 120, 120)
    TARGET, RANGED = "base", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=8, aspd=1, defense=1, spd=1, rng=12)
    IMMUNE = frozenset({"taunt"})   # 거점 공격 몬스터는 도발 무시

    def attack(self):
        self.game.sniper_shot(self.pos, self.target_point(), self.atk)

    def attack_structure(self, s):
        self.game.sniper_shot(self.pos, Vec(s.rect.center), self.atk)


# ---------------- 플레이어 공격 / 근거리 ----------------
class MeleePlayerBasic(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "플레이어 근거리 기본형", "기본", (70, 120, 210)
    TARGET, RANGED = "player", False
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=1)


class Suicide(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "자폭형", "자폭", (230, 60, 160)
    TARGET, RANGED = "player", False
    RADIUS_TILES = 0.35
    # ---- 스탯 ----  (atk = 자폭 피해)
    STATS = Stats(hp=1, atk=7, aspd=1, defense=1, spd=3, rng=1)
    # ---- 특수 수치 ----
    FUSE_TIME = 2.0              # 자폭까지 딜레이(초)
    FUSE_SPEED_MUL = 0.5         # 딜레이 중 추격 속도 배율(기본 이동속도의 절반, 임시값)
    BLAST_RADIUS = 2             # 폭발 반경(타일)

    def __init__(self, game, pos):
        super().__init__(game, pos)
        self.fuse_t = None
        self.exploded = False
        self.blocked_fuse = False    # 구조물에 막혀서 자폭을 시작했는지

    def explode(self):
        if self.exploded:
            return
        self.exploded = True
        # 폭발은 플레이어와 몬스터 모두에게 적용 (구조물에 막혀 자폭한 경우 구조물에도)
        self.game.pending_explosions.append(
            (Vec(self.pos), tiles(self.BLAST_RADIUS), self.atk, self, self.blocked_fuse))

    def on_blocked(self, s):
        """구조물에 막히면 그 자리에서 자폭 준비"""
        if self.fuse_t is None:
            self.fuse_t = 0.0
            self.blocked_fuse = True

    def speed(self):
        s = super().speed()
        return s * self.FUSE_SPEED_MUL if self.fuse_t is not None else s

    def act(self, dt):
        if self.fuse_t is None:
            if self.dist_to_target() <= tiles(self.rng):
                self.fuse_t = 0.0        # 자폭 준비 시작
            else:
                self.move_toward(self.target_point(), dt, tiles(self.rng))
        else:
            if not self.blocked_fuse:
                # 딜레이 동안 느려진 속도로 플레이어 추격 (구조물에 막혀 자폭 중이면 제자리)
                self.move_toward(self.target_point(), dt,
                                 self.radius + self.game.player.radius)
            self.fuse_t += dt
            if self.fuse_t >= self.FUSE_TIME:
                self.explode()
                self.remove = True

    def on_death(self):
        self.explode()               # 처치당하면 그 자리에서 즉시 폭발

    def draw_extra(self, surf):
        if self.fuse_t is not None and int(self.fuse_t * 8) % 2 == 0:
            pygame.draw.circle(surf, RED, self.pos, tiles(self.BLAST_RADIUS), 1)
            pygame.draw.circle(surf, WHITE, self.pos, self.radius, 3)


class Breaker(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "돌파형", "돌파", (60, 80, 170)
    TARGET, RANGED = "player", False
    RADIUS_TILES = 0.4
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=2, aspd=1, defense=2, spd=1, rng=1)
    # ---- 특수 수치 ----
    CHARGE_ATK = 5               # 돌진 공격 피해
    CHARGE_START = 2             # 돌진 시작 거리(rng)
    CHARGE_SPD = 4               # 돌진 속도(spd)
    CHARGE_DIST = 8              # 돌진 최대 거리(타일)
    CHARGE_CD = 6.0              # 돌진이 끝나고 쿨타임(초)
    KNOCKBACK = 5                # 넉백 거리(타일)

    def __init__(self, game, pos):
        super().__init__(game, pos)
        self.charging = False
        self.charge_dir = Vec()
        self.charge_travel = 0.0
        self.charge_start = Vec(self.pos)   # 돌진 시작 지점 (경로 표시용)
        self.charge_cd_t = 0.0

    def tick(self, dt):
        if not self.charging:
            self.charge_cd_t = max(0.0, self.charge_cd_t - dt)

    def end_charge(self):
        self.charging = False
        self.charge_cd_t = self.CHARGE_CD

    def act(self, dt):
        player = self.game.player
        if self.charging:
            step = min(spd_px(self.CHARGE_SPD) * dt, tiles(self.CHARGE_DIST) - self.charge_travel)
            new_pos = self.pos + self.charge_dir * step
            # 거점/구조물에 부딪히면 돌진 피해를 똑같이 주고 충돌 지점에서 멈춤
            s = self.game.blocking_structure(new_pos, self.radius)
            if s:
                self.game.hit_structure(s, self.CHARGE_ATK)
                self.end_charge()
                return
            base = self.game.base
            if circle_hits_rect(new_pos, self.radius, base.rect):
                self.game.hit_base(self.CHARGE_ATK, base.nearest_point(new_pos))
                self.end_charge()
                return
            self.pos += self.charge_dir * step
            self.charge_travel += step
            if self.pos.distance_to(player.pos) <= self.radius + player.radius:
                self.game.hit_player(self.CHARGE_ATK)
                player.knockback(self.charge_dir, self.KNOCKBACK)
                self.end_charge()        # 충돌 지점에서 멈춤
            elif self.charge_travel >= tiles(self.CHARGE_DIST) - 1e-6 or not FIELD.inflate(
                    -2 * self.radius, -2 * self.radius).collidepoint(self.pos):
                self.end_charge()        # 최대 사거리 지점에서 멈춤
            return

        d = self.dist_to_target()
        if self.charge_cd_t <= 0 and d <= tiles(self.CHARGE_START):
            to_player = player.pos - self.pos
            if to_player.length_squared():
                self.charging = True
                self.charge_dir = to_player.normalize()
                self.charge_travel = 0.0
                self.charge_start = Vec(self.pos)
                return
        super().act(dt)

    def draw(self, surf, font, show_range):
        # 돌진 경로 표시: 돌진 시작 지점 ~ 최대 사거리 지점, 폭 = 몸 폭 (몸보다 먼저 그려서 아래에 깔림)
        if self.charging and not self.dying:
            perp = self.charge_dir.rotate(90) * self.radius
            end = self.charge_start + self.charge_dir * tiles(self.CHARGE_DIST)
            pts = [self.charge_start + perp, end + perp, end - perp, self.charge_start - perp]
            _draw_alpha_polygon(surf, pts, (240, 200, 70, 45), (240, 200, 70))
        super().draw(surf, font, show_range)

    def draw_extra(self, surf):
        if self.charging:
            pygame.draw.circle(surf, YELLOW, self.pos, self.radius + 3, 3)
            pygame.draw.line(surf, YELLOW, self.pos, self.pos + self.charge_dir * tiles(1), 2)


# ---------------- 플레이어 공격 / 원거리 ----------------
class RangedPlayerBasic(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "플레이어 원거리 기본형", "원기본", (90, 160, 230)
    TARGET, RANGED = "player", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=5)


class MachineGun(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "기관총형", "기관총", (120, 200, 220)
    TARGET, RANGED = "player", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----  (aspd = 연발 중 사격 속도)
    STATS = Stats(hp=1, atk=1.2, aspd=3, defense=1, spd=1, rng=5)
    # ---- 특수 수치 ----
    BURST_TIME = 3.0             # 연발 지속시간(초)
    PAUSE_TIME = 1.0             # 연발 후 딜레이(초, aspd와 무관한 고정값)
    SPREAD_DEG = 20              # 부채꼴 전체 각도(도)
    BULLET_RANGE = 10            # 탄환 최대 사거리(rng)

    def __init__(self, game, pos):
        super().__init__(game, pos)
        self.state = "idle"          # idle -> burst -> pause -> idle
        self.state_t = 0.0
        self.next_shot = 0.0
        self.burst_target = None     # 구조물에 막혔을 때 연발 대상

    def aim_target(self):
        s = self.burst_target
        if s is not None and s.hp > 0:
            return Vec(s.rect.center), "structure"
        return Vec(self.game.player.pos), "player"

    def fire(self):
        point, hits = self.aim_target()
        aim = point - self.pos
        if not aim.length_squared():
            return
        aim = aim.rotate(random.uniform(-self.SPREAD_DEG / 2, self.SPREAD_DEG / 2))
        self.game.projectiles.append(Projectile(
            self.pos, aim, tiles(self.BULLET_RANGE), self.atk, hits, self.COLOR, 3))

    def on_blocked(self, s):
        """구조물에 막히면 구조물을 향해 연발 부채꼴 공격"""
        self.burst_target = s
        self.state, self.state_t, self.next_shot = "burst", 0.0, 0.0

    def act(self, dt):
        if self.state == "pause":
            self.state_t -= dt
            if self.state_t <= 0:
                self.state = "idle"
                self.burst_target = None
            return
        if self.state == "burst":
            self.state_t += dt
            # aspd = 연발 중 사격 속도
            while self.next_shot < self.BURST_TIME - 1e-6 and self.next_shot <= self.state_t:
                self.fire()
                self.next_shot += 1 / self.aspd
            if self.state_t >= self.BURST_TIME:
                self.state, self.state_t = "pause", self.PAUSE_TIME
            return
        rng_px = tiles(self.rng)
        if self.dist_to_target() > rng_px:
            self.move_toward(self.target_point(), dt, rng_px)
        else:
            self.state, self.state_t, self.next_shot = "burst", 0.0, 0.0
            self.act(0.0)            # 진입 즉시 첫 발

    def draw_extra(self, surf):
        if self.state == "burst":
            aim = self.aim_target()[0] - self.pos
            if aim.length_squared():
                aim = aim.normalize() * tiles(1)
                for a in (-self.SPREAD_DEG / 2, self.SPREAD_DEG / 2):
                    pygame.draw.line(surf, self.COLOR, self.pos, self.pos + aim.rotate(a), 1)


class PuddleThrower(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "장판형", "장판", (150, 100, 220)
    TARGET, RANGED = "player", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----  (atk = 장판 1회 피해)
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=5)
    # ---- 특수 수치 ----
    PUDDLE_RADIUS = 2            # 장판 반경(타일)
    PUDDLE_DURATION = 6.0        # 장판 지속시간(초)
    PUDDLE_TICK = 1.5            # 피해 간격(초)

    def attack(self):
        shell = Shell(self.pos, self.game.player.pos, self.atk, tiles(self.PUDDLE_RADIUS), "puddle")
        shell.owner = self
        self.game.shells.append(shell)


# ---------------- 보스 ----------------
class BossPart:
    """보스 부위(포격포 / 요격 포탑) 공통: 위치 / 내구도 / 무력화 / 연발 상태"""

    def __init__(self, name, offset, facing, hit_radius, durability):
        self.name = name
        self.offset = Vec(offset)        # 보스 중심 기준 위치(px)
        self.facing = Vec(facing)        # 정면 방향(요격 포탑용)
        self.hit_radius = hit_radius
        self.max_dur = self.dur = durability
        self.disabled_t = 0.0
        self.enabled = True              # False = 솔로 모드에서 꺼진 요격 포탑 (작동·피격 안 함)
        self.timer = 0.0                 # 포격포 공격 타이머
        self.state, self.state_t, self.next_shot = "idle", 0.0, 0.0   # 요격 포탑 연발 상태

    @property
    def active(self):
        return self.disabled_t <= 0

    def pos(self, boss):
        return boss.pos + self.offset

    def damage(self, dmg, disable_time):
        """작동 중일 때만 내구도가 깎이고, 0이 되면 일정 시간 무력화"""
        if not self.active:
            return
        self.dur -= dmg
        if self.dur <= 1e-9:
            self.disabled_t = disable_time
            self.state = "idle"

    def tick(self, dt):
        if not self.active:
            self.disabled_t -= dt
            if self.disabled_t <= 0:
                self.dur = self.max_dur      # 복구


class TransportBoss(Monster):
    """
    강화 수송형 보스 (수송형 + 포격형 + 기관총형)
    - 본체: 플레이어를 무시하고 거점으로 진격. 방어 시설은 닿자마자 파괴 후 짧은 경직.
            거점에 닿으면 거점 체력이 0이 되어 패배. 저지 불가.
    - 포격포(본체 위): 느린 공격속도로 플레이어에게 포격 -> 착탄 시 범위 피해 + 플레이어 공격 기본형 3마리 소환
                       (포격포 자체는 피해를 받지 않음. 포격포 쪽으로 쏜 탄은 본체가 맞음)
    - 요격 포탑(앞뒤좌우 각 면): 정면 기준 각도 안에 들어온 플레이어에게 기관총형과 같은 연발
                       받은 피해의 1/3은 본체도 받음. 내구도가 0이 되면 일정 시간 무력화 후 복구
    """
    # ---- 정보 ----
    NAME, LABEL, COLOR = "강화 수송형(보스)", "보스", (200, 95, 45)
    TARGET, RANGED = "base", False
    HALF_TILES = 1.5             # 본체 정사각형 반 변(타일) -> 3x3 타일 (임시값)
    RADIUS_TILES = 1.5           # 폭발 판정 / 밀어내기용 원 크기
    HEAVY = True
    # ---- 스탯 ---- (HP, def는 임시값)
    STATS = Stats(hp=100, atk=1, aspd=1, defense=1, spd=1, rng=1)
    IMMUNE = frozenset({"slow", "knockback", "stun", "taunt"})   # 저지 불가
    # ---- 특수 수치 (기획서에 수치가 없는 것은 임시값) ----
    STAGGER_TIME = 0.5           # 방어 시설 파괴 후 경직(초)
    PART_TO_BODY = 1 / 3         # 요격 포탑 피해 중 본체가 받는 비율
    PART_DISABLE_TIME = 5.0      # 요격 포탑 무력화 시간(초)
    # 포격포 (사거리 / 범위 피해 방식은 포격형과 같음, 피해를 받지 않음)
    CANNON_ATK = 1
    CANNON_ASPD = 0.25           # 느린 공격속도 (4초에 1발, 임시값)
    CANNON_RNG = Artillery.STATS.rng
    CANNON_BLAST = Artillery.BLAST_RADIUS
    SPORE_TYPE = MeleePlayerBasic
    SPORE_COUNT = 3              # 포탄 1발당 소환 수
    SPORE_CAP = 30               # 포탄으로 소환된 좀비 상한선
    # 요격 포탑 (공격 방식은 기관총형과 같음)
    TURRET_DURABILITY = 8
    TURRET_ARC = 100             # 정면 기준 전체 공격 각도(도)
    SOLO_TURRET_ARC = 180        # 솔로 모드: 진행 방향 기준 좌우 2기만 작동, 각도 확대 (임시값)
    TURRET_ATK = MachineGun.STATS.atk
    TURRET_ASPD = MachineGun.STATS.aspd
    TURRET_RNG = MachineGun.STATS.rng
    TURRET_BULLET_RANGE = MachineGun.BULLET_RANGE
    TURRET_SPREAD = MachineGun.SPREAD_DEG

    def __init__(self, game, pos):
        super().__init__(game, pos)
        self.half = tiles(self.HALF_TILES)
        self.stagger_t = 0.0
        self.spores = []                 # 포탄으로 소환한 좀비 (상한선 계산용)
        self.cannon = BossPart("포격포", (0, 0), (0, 0), tiles(0.45), 0)   # 위치 / 공격 타이머만 사용
        self.turrets = [
            BossPart(name, d * self.half, d, tiles(0.3), self.TURRET_DURABILITY)
            for name, d in (("우", Vec(1, 0)), ("좌", Vec(-1, 0)), ("하", Vec(0, 1)), ("상", Vec(0, -1)))
        ]
        # 솔로 모드: 진행 방향 기준 좌우 2기만 작동 (등장 시점에 한 번 결정)
        self.turret_arc = self.TURRET_ARC
        if getattr(game, "solo", False):
            self.turret_arc = self.SOLO_TURRET_ARC
            d = game.base.nearest_point(self.pos) - self.pos
            # 대각선이면 주된 이동 축 기준: 가로 이동 -> 상·하 면이 좌우, 세로 이동 -> 우·좌 면이 좌우
            off = (0, 1) if abs(d.x) >= abs(d.y) else (2, 3)
            for i in off:
                self.turrets[i].enabled = False

    def body_rect(self, pos=None):
        p = self.pos if pos is None else pos
        size = round(self.half * 2)
        r = pygame.Rect(0, 0, size, size)
        r.center = (round(p.x), round(p.y))
        return r

    # ---------- 피해 ----------
    def hit_test(self, pr):
        if any(t.enabled and pr.pos.distance_to(t.pos(self)) <= t.hit_radius + pr.radius
               for t in self.turrets):
            return True
        return circle_hits_rect(pr.pos, pr.radius, self.body_rect())

    def on_projectile_hit(self, pr):
        # 1) 각 면에 튀어나온 요격 포탑 (꺼진 포탑은 건너뜀)
        for t in self.turrets:
            if t.enabled and pr.pos.distance_to(t.pos(self)) <= t.hit_radius + pr.radius:
                self.hit_part(t, pr.atk)
                return
        # 2) 본체 (포격포는 피해를 받지 않으므로 포격포 쪽으로 쏜 탄도 본체가 맞음)
        self.take_damage(pr.atk)

    def hit_part(self, part, atk):
        dmg = calc_damage(atk, self.defense)
        was_active = part.active
        part.damage(dmg, self.PART_DISABLE_TIME)
        self.game.text(part.pos(self), f"-{fmt(dmg)}", YELLOW)
        if was_active and not part.active:
            self.game.text(part.pos(self) + Vec(0, -14), f"{part.name} 무력화", RED)
        self.lose_hp(dmg * self.PART_TO_BODY)

    # ---------- 갱신 ----------
    def tick(self, dt):
        """부위들은 경직 중에도 동작"""
        self.update_cannon(dt)
        for t in self.turrets:
            t.tick(dt)
            self.update_turret(t, dt)

    def act(self, dt):
        if self.stagger_t > 0:
            self.stagger_t -= dt
            return
        target = self.game.base.nearest_point(self.pos)
        d = target - self.pos
        dist = d.length()
        if dist > 1e-6:
            self.pos = self.pos + d / dist * min(self.speed() * dt, dist)
        rect = self.body_rect()
        # 방어 시설은 닿자마자 즉시 파괴 + 짧은 경직
        hit = [s for s in self.game.structures.values() if s.rect.colliderect(rect)]
        for s in hit:
            self.game.destroy_structure(s)
        if hit:
            self.stagger_t = self.STAGGER_TIME
        # 거점에 닿으면 거점 체력 전부 소실 -> 패배
        if rect.inflate(2, 2).colliderect(self.game.base.rect):
            self.game.base_destroyed_by(self)

    # ---------- 포격포 ----------
    def alive_spores(self):
        self.spores = [m for m in self.spores if not m.remove and not m.dying]
        return len(self.spores)

    def update_cannon(self, dt):
        c = self.cannon
        c.timer += dt
        if c.timer < 1 / self.CANNON_ASPD:
            return
        player = self.game.player
        if self.pos.distance_to(player.pos) <= tiles(self.CANNON_RNG):
            c.timer = 0.0
            shell = Shell(self.pos, player.pos, self.CANNON_ATK, tiles(self.CANNON_BLAST), "spore")
            shell.owner = self
            self.game.shells.append(shell)

    def release_spores(self, pos):
        """포탄 착탄 후 좀비 소환. 상한선까지 SPORE_COUNT 이상 비어 있어야 소환"""
        if self.alive_spores() > self.SPORE_CAP - self.SPORE_COUNT:
            return
        for _ in range(self.SPORE_COUNT):
            offset = Vec(random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6)) * TILE
            p = pos + offset
            clamp_to_field(p, tiles(self.SPORE_TYPE.RADIUS_TILES))
            self.spores.append(self.game.spawn(self.SPORE_TYPE, p))

    # ---------- 요격 포탑 ----------
    def turret_sees_player(self, t):
        v = self.game.player.pos - t.pos(self)
        if not v.length_squared() or v.length() > tiles(self.TURRET_RNG):
            return False
        angle = (t.facing.angle_to(v) + 180) % 360 - 180
        return abs(angle) <= self.turret_arc / 2

    def update_turret(self, t, dt):
        if not t.enabled or not t.active:
            return
        if t.state == "pause":
            t.state_t -= dt
            if t.state_t <= 0:
                t.state = "idle"
            return
        sees = self.turret_sees_player(t)
        if t.state == "idle":
            if not sees:
                return
            t.state, t.state_t, t.next_shot = "burst", 0.0, 0.0     # 락온
        if not sees:                     # 락온이 풀리면 연발 중단
            t.state, t.state_t = "pause", MachineGun.PAUSE_TIME
            return
        t.state_t += dt
        while t.next_shot < MachineGun.BURST_TIME - 1e-6 and t.next_shot <= t.state_t:
            aim = (self.game.player.pos - t.pos(self)).rotate(
                random.uniform(-self.TURRET_SPREAD / 2, self.TURRET_SPREAD / 2))
            self.game.projectiles.append(Projectile(
                t.pos(self), aim, tiles(self.TURRET_BULLET_RANGE), self.TURRET_ATK, "player",
                self.COLOR, 3))
            t.next_shot += 1 / self.TURRET_ASPD
        if t.state_t >= MachineGun.BURST_TIME:
            t.state, t.state_t = "pause", MachineGun.PAUSE_TIME

    # ---------- 그리기 ----------
    def draw(self, surf, font, show_range):
        rect = self.body_rect()
        if self.dying:
            k = 1 - self.death_t / DEATH_ANIM_TIME
            pygame.draw.rect(surf, (90, 60, 50), rect.inflate(-rect.w * (1 - k), -rect.h * (1 - k)))
            return
        if show_range:
            pygame.draw.circle(surf, (80, 60, 40), self.pos, tiles(self.CANNON_RNG), 1)
            for t in self.turrets:
                if not t.enabled:
                    continue
                p = t.pos(self)
                for a in (-self.turret_arc / 2, self.turret_arc / 2):
                    pygame.draw.line(surf, (60, 70, 90), p, p + t.facing.rotate(a) * tiles(self.TURRET_RNG), 1)
        body_color = (230, 230, 230) if self.stagger_t > 0 else self.COLOR
        pygame.draw.rect(surf, body_color, rect, border_radius=6)
        pygame.draw.rect(surf, WHITE, rect, 2, border_radius=6)
        # 요격 포탑
        for t in self.turrets:
            if not t.enabled:            # 솔로 모드에서 꺼진 포탑은 그리지 않음
                continue
            p = t.pos(self)
            color = (90, 90, 90) if not t.active else (YELLOW if t.state == "burst" else (120, 200, 220))
            pygame.draw.circle(surf, color, p, t.hit_radius)
            pygame.draw.line(surf, WHITE, p, p + t.facing * t.hit_radius * 1.6, 3)
        # 포격포
        c = self.cannon
        pygame.draw.circle(surf, (240, 170, 60), c.pos(self), c.hit_radius)
        pygame.draw.circle(surf, WHITE, c.pos(self), c.hit_radius, 2)
        # 체력바 + 이름
        bar = pygame.Rect(rect.left, rect.top - 12, rect.w, 6)
        pygame.draw.rect(surf, (60, 20, 20), bar)
        pygame.draw.rect(surf, RED, (bar.x, bar.y, bar.w * max(self.hp, 0) / self.STATS.hp, bar.h))
        img = font.render(f"{self.LABEL} {fmt(max(self.hp, 0))}", True, WHITE)
        surf.blit(img, img.get_rect(center=(rect.centerx, rect.top - 22)))


# ---------------- 보스 2: 독성 둥지 ----------------
def _signed_angle(a, b):
    """a 방향에서 b 방향까지 각도(-180~180)"""
    return (a.angle_to(b) + 180) % 360 - 180


class AcidSprayer:
    """
    산성 분출 (독성 둥지 / 둥지 분열체 공용)
    - 쿨타임이 돌면 플레이어가 사거리 안에 들어왔을 때 2초 예고 시작
    - 예고 중에도 플레이어를 조준, 마지막 0.5초는 방향 고정 -> 부채꼴 범위 피해
    - 사거리는 본체 가장자리부터 잼. 좀비에게는 피해 없음. 분출 중에도 이동 가능
    """
    ACID_ARC = 100               # 부채꼴 전체 각도(도)
    ACID_RANGE = 3               # 사거리(rng, 본체 가장자리 기준)
    ACID_ATK = 5                 # 피해
    ACID_WARN = 2.0              # 예고 시간(초)
    ACID_LOCK = 0.5              # 예고 중 마지막 방향 고정 시간(초)
    ACID_CD = 7.0                # 쿨타임(초)
    ACID_FLASH = 0.2             # 분출 이펙트 표시 시간(초, 연출용)

    def init_acid(self, first_cd):
        self.acid_cd = first_cd
        self.acid_t = None           # 예고 경과 시간 (None = 예고 중 아님)
        self.acid_dir = Vec(1, 0)
        self.acid_flash = 0.0

    def acid_reach(self):
        return tiles(self.HALF_TILES + self.ACID_RANGE)

    def acid_cooldown(self):
        return self.ACID_CD

    def acid_blocked(self):
        """True면 지금은 예고를 시작하지 않음 (솔로 분열체용)"""
        return False

    def acid_locked(self):
        return self.acid_t is not None and self.acid_t >= self.ACID_WARN - self.ACID_LOCK

    def update_acid(self, dt):
        self.acid_flash = max(0.0, self.acid_flash - dt)
        player = self.game.player
        to_p = player.pos - self.pos
        if self.acid_t is None:
            self.acid_cd -= dt
            if (self.acid_cd <= 0 and to_p.length() <= self.acid_reach() + player.radius
                    and not self.acid_blocked()):
                self.acid_t = 0.0        # 예고 시작
                if to_p.length_squared():
                    self.acid_dir = to_p.normalize()
            return
        self.acid_t += dt
        if not self.acid_locked() and to_p.length_squared():
            self.acid_dir = to_p.normalize()     # 예고 중에도 조준 (마지막 0.5초는 고정)
        if self.acid_t >= self.ACID_WARN:
            self.fire_acid()
            self.acid_t = None
            self.acid_cd = self.acid_cooldown()

    def fire_acid(self):
        player = self.game.player
        v = player.pos - self.pos
        d = v.length()
        if d <= self.acid_reach() + player.radius and (
                d < 1e-6 or abs(_signed_angle(self.acid_dir, v)) <= self.ACID_ARC / 2):
            self.game.hit_player(self.ACID_ATK)
        self.acid_flash = self.ACID_FLASH

    def draw_acid(self, surf):
        if self.acid_t is None and self.acid_flash <= 0:
            return
        reach = self.acid_reach()
        if self.acid_t is None:
            fill, line = (170, 230, 60, 150), (200, 250, 90)   # 분출 순간
        elif self.acid_locked():
            fill, line = (230, 80, 60, 60), (240, 90, 70)      # 방향 고정
        else:
            fill, line = (150, 220, 60, 45), (150, 220, 60)    # 조준 중
        steps = 10
        pts = [Vec(self.pos)] + [self.pos + self.acid_dir.rotate(
            -self.ACID_ARC / 2 + self.ACID_ARC * i / steps) * reach for i in range(steps + 1)]
        box = pygame.Rect(self.pos.x - reach, self.pos.y - reach, reach * 2, reach * 2)
        layer = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.polygon(layer, fill, [(p.x - box.x, p.y - box.y) for p in pts])
        surf.blit(layer, box.topleft)
        pygame.draw.polygon(surf, line, pts, 2)


def _draw_square_body(m, surf, font, color):
    """정사각형 보스 몸통 + 체력바 + 이름"""
    rect = m.body_rect()
    pygame.draw.rect(surf, color, rect, border_radius=6)
    pygame.draw.rect(surf, WHITE, rect, 2, border_radius=6)
    bar = pygame.Rect(rect.left, rect.top - 12, rect.w, 6)
    pygame.draw.rect(surf, (60, 20, 20), bar)
    pygame.draw.rect(surf, RED, (bar.x, bar.y, bar.w * max(m.hp, 0) / m.STATS.hp, bar.h))
    img = font.render(f"{m.label} {fmt(max(m.hp, 0))}", True, WHITE)
    surf.blit(img, img.get_rect(center=(rect.centerx, rect.top - 22)))


class ToxicNest(AcidSprayer, Monster):
    """
    자폭형 강화 버전 보스 (자폭형 + 수송형)
    - 거점 중심 기준 시계 방향 나선 초계 -> 본체가 거점에 닿으면 거점 체력 전부 소실(패배). 도발 무시
      (안전장치: 나선이 맵 밖으로 나가게 되면 회전 방향을 반대로 바꿈. 거점이 중앙이면 일어나지 않음)
    - 나선 경로 위 구조물은 접촉 즉시 파괴 + 0.5초 경직
    - 12초마다 자폭형 3마리 소환 (상한 12, 3마리 자리가 없으면 중단). 둥지가 죽어도 자폭형은 남음
    - 산성 분출 (AcidSprayer)
    - HP 0 -> 둥지 분열체 알파 / 베타로 분리 (수송형의 사망 시 소환과 같은 방식)
    """
    # ---- 정보 ----
    NAME, LABEL, COLOR = "독성 둥지(보스)", "둥지", (110, 165, 60)
    TARGET, RANGED = "base", False
    HALF_TILES = 1.5             # 본체 정사각형 반 변(타일) -> 3x3 타일 (임시값)
    RADIUS_TILES = 1.5           # 폭발 판정 / 밀어내기용 원 크기
    HEAVY = True
    # ---- 스탯 ---- (임시값)
    STATS = Stats(hp=100, atk=1, aspd=1, defense=1, spd=1, rng=1)
    IMMUNE = frozenset({"taunt", "knockback", "stun"})    # 도발 / 넉백 / 기절 무시 (감속만 받음)
    # ---- 특수 수치 (임시값) ----
    SPIRAL_START = 11            # 나선 시작 반경(타일, 거점 중심 기준. 테스트 맵 40x26 기준)
    SPIRAL_SHRINK = 0.0625       # 반경 감소 속도(초당 타일)
    STAGGER_TIME = 0.5           # 구조물 파괴 후 경직(초)
    SUMMON_TYPE = Suicide
    SUMMON_COUNT = 3             # 1회 소환 수
    SUMMON_INTERVAL = 12.0       # 소환 주기(초)
    SUMMON_CAP = 12              # 소환한 자폭형 상한선
    SPLIT_HP_RATIO = 0.4         # 분열체 체력 = 둥지 최대 체력의 40%
    SPLIT_GAP = 1.2              # 분열체가 좌우로 떨어져 생기는 거리(타일)

    def __init__(self, game, pos):
        center = Vec(game.base.rect.center)
        super().__init__(game, center + Vec(tiles(self.SPIRAL_START), 0))   # 시작 반경 위에서 등장
        self.label = self.LABEL
        self.half = tiles(self.HALF_TILES)
        self.spiral_r = tiles(self.SPIRAL_START)
        self.turn = 1                # 1 = 시계 방향 (화면 y축이 아래라 각도 증가 = 시계 방향)
        self.stagger_t = 0.0
        self.summon_t = 0.0
        self.summons = []
        self.init_acid(self.ACID_CD)

    def body_rect(self, pos=None):
        p = self.pos if pos is None else pos
        size = round(self.half * 2)
        r = pygame.Rect(0, 0, size, size)
        r.center = (round(p.x), round(p.y))
        return r

    def hit_test(self, pr):
        return circle_hits_rect(pr.pos, pr.radius, self.body_rect())

    # ---------- 갱신 ----------
    def tick(self, dt):
        """소환 / 산성 분출은 경직 중에도 동작"""
        self.update_acid(dt)
        self.summon_t += dt
        if self.summon_t >= self.SUMMON_INTERVAL:
            self.summon_t = 0.0
            self.summon()

    def summon(self):
        self.summons = [m for m in self.summons if not m.remove and not m.dying]
        if len(self.summons) > self.SUMMON_CAP - self.SUMMON_COUNT:
            return                   # 3마리 분량 자리가 없으면 소환 중단
        r = tiles(self.SUMMON_TYPE.RADIUS_TILES)
        for _ in range(self.SUMMON_COUNT):
            p = self.pos + Vec(1, 0).rotate(random.uniform(0, 360)) * (self.half + r + tiles(0.2))
            clamp_to_field(p, r)
            self.summons.append(self.game.spawn(self.SUMMON_TYPE, p))

    def act(self, dt):
        if self.stagger_t > 0:
            self.stagger_t -= dt
            return
        center = Vec(self.game.base.rect.center)
        self.spiral_r = max(0.0, self.spiral_r - tiles(self.SPIRAL_SHRINK) * dt)
        rel = self.pos - center
        if rel.length_squared() < 1e-6:
            rel = Vec(1, 0)
        step = self.speed() * dt
        nxt = self.pos
        for _ in range(2):
            ang = step / max(self.spiral_r, tiles(0.5)) * 57.29578 * self.turn
            nxt = center + rel.normalize().rotate(ang) * self.spiral_r
            if FIELD.contains(self.body_rect(nxt)):
                break
            self.turn = -self.turn   # 맵 경계에 닿으면 회전 방향 반전 (안전장치)
        d = nxt - self.pos
        dist = d.length()
        if dist > 1e-6:              # 넉백 등으로 궤도에서 벗어나면 궤도로 돌아옴
            self.pos = self.pos + d / dist * min(dist, step * 1.5 + tiles(self.SPIRAL_SHRINK) * dt)
        rect = self.body_rect()
        # 구조물은 닿자마자 즉시 파괴 + 짧은 경직
        hit = [s for s in self.game.structures.values() if s.rect.colliderect(rect)]
        for s in hit:
            self.game.destroy_structure(s)
        if hit:
            self.stagger_t = self.STAGGER_TIME
        # 본체가 거점에 닿으면 거점 체력 전부 소실 -> 패배
        if rect.inflate(2, 2).colliderect(self.game.base.rect):
            self.game.base_destroyed_by(self)

    def on_death(self):
        """둥지 분열체 알파 / 베타로 분리 (좌우로 나뉘어 생성)"""
        group = []
        for i, (name, side) in enumerate((("알파", -1), ("베타", 1))):
            maker = functools.partial(NestSplit, name=name, group=group, index=i)
            self.game.pending_spawns.append((maker, self.pos + Vec(side * tiles(self.SPLIT_GAP), 0)))

    # ---------- 그리기 ----------
    def draw(self, surf, font, show_range):
        rect = self.body_rect()
        if self.dying:
            k = 1 - self.death_t / DEATH_ANIM_TIME
            pygame.draw.rect(surf, (70, 90, 50), rect.inflate(-rect.w * (1 - k), -rect.h * (1 - k)))
            return
        if show_range:
            pygame.draw.circle(surf, (60, 80, 50), self.game.base.rect.center, self.spiral_r, 1)
            pygame.draw.circle(surf, (70, 90, 50), self.pos, self.acid_reach(), 1)
        self.draw_acid(surf)
        _draw_square_body(self, surf, font, (230, 230, 230) if self.stagger_t > 0 else self.COLOR)


class NestSplit(AcidSprayer, Monster):
    """
    둥지 분열체 (알파 / 베타)
    - 초계하지 않고 플레이어 추격. 자폭형 소환 없음, 산성 분출 쿨타임 5초 (솔로 6초)
    - 처치되면 자폭 범위를 표시하며 2초 퓨즈 동안 절반 속도로 추격 후 자폭 (피해 10, 반경 2.5)
      퓨즈 중에는 무적 + 도발 무시. 폭발은 플레이어와 몬스터 모두에게 적용
    - 솔로 모드: 알파 / 베타 산성 분출 쿨타임을 2.5초 어긋나게 시작, 한쪽이 예고 중이면 다른 쪽은 시작하지 않음
    (그룹 배정 / 체력 비율 우선 / 도발 등 멀티 추격 규칙은 플레이어가 1명인 테스트 맵에서는 해당 없음)
    """
    # ---- 정보 ----
    NAME, LABEL, COLOR = "둥지 분열체", "분열체", (150, 195, 70)
    TARGET, RANGED = "player", False
    HALF_TILES = 1.0             # 2x2 타일 (임시값)
    RADIUS_TILES = 1.0
    HEAVY = True
    # ---- 스탯 ---- (임시값)
    STATS = Stats(hp=ToxicNest.STATS.hp * ToxicNest.SPLIT_HP_RATIO, atk=1, aspd=1, defense=1, spd=2, rng=1)
    # ---- 특수 수치 (임시값) ----
    ACID_CD = 5.0
    SOLO_ACID_CD = 6.0
    SOLO_ACID_OFFSET = 2.5       # 솔로: 알파 / 베타 쿨타임 어긋남(초)
    FUSE_TIME = Suicide.FUSE_TIME
    FUSE_SPEED_MUL = Suicide.FUSE_SPEED_MUL
    BLAST_ATK = 10
    BLAST_RADIUS = 2.5           # 자폭 반경(타일)

    def __init__(self, game, pos, name="분열체", group=None, index=0):
        super().__init__(game, pos)
        self.label = name
        self.group = group if group is not None else []
        self.group.append(self)
        self.half = tiles(self.HALF_TILES)
        self.solo = getattr(game, "solo", False)
        offset = self.SOLO_ACID_OFFSET * index if self.solo else 0.0
        self.init_acid(self.acid_cooldown() + offset)
        self.fuse_t = None
        self.exploded = False

    body_rect = ToxicNest.body_rect
    hit_test = ToxicNest.hit_test

    def acid_cooldown(self):
        return self.SOLO_ACID_CD if self.solo else self.ACID_CD

    def acid_blocked(self):
        return self.solo and any(o is not self and o.acid_t is not None for o in self.group)

    def can_be_taunted(self):
        return self.fuse_t is None and super().can_be_taunted()   # 퓨즈 중 도발 무시

    def take_damage(self, atk, src_pos=None):
        if self.fuse_t is not None:
            return                   # 퓨즈 중 무적
        super().take_damage(atk, src_pos)

    def on_death(self):
        """처치되면 바로 사라지지 않고 자폭 퓨즈 시작"""
        self.dying = False
        self.hp = 0
        self.fuse_t = 0.0
        self.acid_t = None
        self.game.text(self.pos, "자폭 준비!", RED)

    def speed(self):
        s = super().speed()
        return s * self.FUSE_SPEED_MUL if self.fuse_t is not None else s

    def tick(self, dt):
        if self.fuse_t is None:
            self.update_acid(dt)
            return
        self.fuse_t += dt
        if self.fuse_t >= self.FUSE_TIME:
            self.explode()
            self.remove = True

    def act(self, dt):
        player = self.game.player
        stop = self.half + player.radius
        if self.pos.distance_to(player.pos) > stop:
            self.move_toward(player.pos, dt, stop)

    def explode(self):
        if self.exploded:
            return
        self.exploded = True
        self.game.pending_explosions.append(
            (Vec(self.pos), tiles(self.BLAST_RADIUS), self.BLAST_ATK, self, False))
        if all(o.exploded for o in self.group):
            self.game.text(self.pos + Vec(0, -tiles(1)), "독성 둥지 클리어!", YELLOW)

    def draw(self, surf, font, show_range):
        if show_range and self.fuse_t is None:
            pygame.draw.circle(surf, (70, 90, 50), self.pos, self.acid_reach(), 1)
        self.draw_acid(surf)
        color = self.COLOR
        if self.fuse_t is not None:
            color = (230, 230, 230) if int(self.fuse_t * 8) % 2 == 0 else (200, 80, 80)
            pygame.draw.circle(surf, RED, self.pos, tiles(self.BLAST_RADIUS), 2)   # 자폭 범위 (따라 움직임)
        _draw_square_body(self, surf, font, color)


# ---------------- 보스 3: 철갑 파쇄자 ----------------
def _rect_gap(a, b):
    """두 사각형 가장자리 사이 거리(px, 겹치면 0)"""
    dx = max(0, b.left - a.right, a.left - b.right)
    dy = max(0, b.top - a.bottom, a.top - b.bottom)
    return Vec(dx, dy).length()


def _draw_alpha_polygon(surf, pts, fill, line):
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    box = pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    layer = pygame.Surface(box.size, pygame.SRCALPHA)
    pygame.draw.polygon(layer, fill, [(p.x - box.x, p.y - box.y) for p in pts])
    surf.blit(layer, box.topleft)
    pygame.draw.polygon(surf, line, pts, 2)


class IronCrusher(Monster):
    """
    장갑형 + 돌파형 강화 버전 보스 (철갑 파쇄자)
    - 방향별 장갑: 바라보는 방향 기준 정면 90도 / 후면 90도 / 나머지 측면. 기절 중에는 전 방향 def 0
      정면 def는 남은 장갑판 수에 따라 20 -> 14 -> 8 -> 0, 장갑판이 모두 깨지면 측면도 0
    - 저지 불가(부분): 감속 / 넉백 / 기절 무시, 도발은 받음 (돌진 충돌로 인한 자기 기절은 예외)
    - 거점으로 진격하다 반경 8타일 안에 플레이어가 오면 추격, 10타일 밖으로 벗어나면 놓침
      돌진 쿨타임 중에는 추격하며 근접 공격
    - 돌진: 대상이 6rng(가장자리 기준) 안이면 정지 후 예고(1.5초, 마지막 0.5초 조준 고정) -> 8spd로 최대 12타일
        플레이어 충돌: 피해 8 + 넉백 5타일, 그 자리에서 멈춤
        구조물 충돌: 구조물 즉시 파괴 + 3초 기절 + 장갑판 1장 파괴
        거점 충돌: 거점 피해 20 + 3초 기절 (장갑판은 안 깨짐)
        맵 경계 충돌: 1.5초 기절 (장갑판은 안 깨짐)
      플레이어가 반경 안에 없고 거점이 6rng(가장자리끼리) 안이면 거점으로 돌진
    - 장갑판(BossPart): 정면 누적 피해(def 적용 전) 30마다 1장 파괴 (솔로 20)
    - 광폭화(장갑판 0장): 전 방향 def 0, 돌진 쿨 3초, 예고 1초, spd 2, 구조물 충돌 기절 2초
    - 솔로 모드: 예고 2초(광폭화 1.5초), 장갑판 파괴 누적 피해 20
    (도발 / 대상 재선택 / 멀티 대상 우선순위는 플레이어가 1명이고 도발이 미구현인 테스트 맵에서는 해당 없음)
    """
    # ---- 정보 ----
    NAME, LABEL, COLOR = "철갑 파쇄자(보스)", "철갑", (125, 135, 160)
    TARGET, RANGED = "player", False
    HALF_TILES = 1.0             # 2x2 타일 (임시값)
    RADIUS_TILES = 1.0
    HEAVY = True
    # ---- 스탯 ---- (임시값, defense는 정면 장갑판 3장 기준. 실제 방어력은 방향별로 계산)
    STATS = Stats(hp=100, atk=3, aspd=1, defense=20, spd=1.5, rng=1)
    IMMUNE = frozenset({"slow", "knockback", "stun"})   # 저지 불가(부분) - 도발은 받음
    # ---- 특수 수치 (임시값) ----
    FRONT_DEF = {3: 20, 2: 14, 1: 8, 0: 0}   # 남은 장갑판 수 -> 정면 def
    SIDE_DEF = 5
    REAR_DEF = 0
    FRONT_HALF_ARC = 45          # 정면: 바라보는 방향 기준 좌우 45도
    REAR_HALF_ARC = 45           # 후면: 등 뒤 기준 좌우 45도
    DETECT_RANGE = 8             # 플레이어 감지 반경(타일)
    LOSE_RANGE = 10              # 대상을 놓치는 반경(타일)
    CHARGE_START = 6             # 돌진 시작 거리(rng, 가장자리 기준)
    CHARGE_SPD = 8               # 돌진 속도(spd) = 초당 4타일
    CHARGE_DIST = 12             # 돌진 최대 거리(타일)
    CHARGE_ATK = 8               # 돌진 피해
    KNOCKBACK = 5                # 돌진에 맞은 플레이어 넉백(타일)
    CHARGE_CD = 6.0              # 돌진이 끝나고 쿨타임(초)
    WARN_TIME = 1.5              # 돌진 예고(초)
    LOCK_TIME = 0.5              # 예고 중 마지막 조준 고정(초)
    STRUCT_STUN = 3.0            # 구조물 충돌 기절(초)
    BASE_STUN = 3.0              # 거점 충돌 기절(초)
    EDGE_STUN = 1.5              # 맵 경계 충돌 기절(초)
    BASE_ATK = 20                # 거점 충돌 피해
    ARMOR_PLATES = 3
    ARMOR_BREAK_ATK = 30         # 정면 누적 피해(def 적용 전) 이만큼이면 장갑판 1장 파괴
    # 광폭화
    RAGE_CD = 3.0
    RAGE_WARN = 1.0
    RAGE_SPD = 2
    RAGE_STRUCT_STUN = 2.0
    # 솔로 모드
    SOLO_WARN = 2.0
    SOLO_RAGE_WARN = 1.5
    SOLO_ARMOR_BREAK_ATK = 20

    def __init__(self, game, pos):
        super().__init__(game, pos)
        self.label = self.LABEL
        self.half = tiles(self.HALF_TILES)
        self.solo = getattr(game, "solo", False)
        brk = self.SOLO_ARMOR_BREAK_ATK if self.solo else self.ARMOR_BREAK_ATK
        # 장갑판: 내구도 = 장갑판이 깨지는 정면 누적 피해. 깨지면 복구되지 않음(무력화 시간 무한)
        self.plates = [BossPart(f"장갑판{i + 1}", (0, 0), (0, 0), 0, brk) for i in range(self.ARMOR_PLATES)]
        self.facing = Vec(-1, 0)     # 바라보는 방향 (이동 / 조준 / 돌진 방향)
        self.target = None           # 추격 중인 플레이어 (None = 거점으로 진격)
        self.state = "move"          # move | warn | charge
        self.warn_t = 0.0
        self.aim_base = False        # True = 거점 돌진 예고
        self.charging = False        # main.separate()에서 돌진 중에는 밀어내기 제외
        self.charge_dir = Vec(-1, 0)
        self.charge_travel = 0.0
        self.charge_cd_t = 0.0
        self.last_zone = ""          # 마지막으로 맞은 방향 (테스트 표시용)

    body_rect = ToxicNest.body_rect
    hit_test = ToxicNest.hit_test

    # ---------- 상태 ----------
    def plates_left(self):
        return sum(p.active for p in self.plates)

    def enraged(self):
        return self.plates_left() == 0

    def warn_time(self):
        if self.solo:
            return self.SOLO_RAGE_WARN if self.enraged() else self.SOLO_WARN
        return self.RAGE_WARN if self.enraged() else self.WARN_TIME

    def charge_cooldown(self):
        return self.RAGE_CD if self.enraged() else self.CHARGE_CD

    def speed(self):
        return spd_px(self.RAGE_SPD if self.enraged() else self.spd)

    # ---------- 방향별 장갑 ----------
    def zone_defense(self, src_pos):
        """피해가 날아온 위치 -> (방향 이름, def)"""
        if self.stun_t > 0:
            return "약점", 0                 # 기절 중에는 전 방향 def 0
        v = (src_pos - self.pos) if src_pos is not None else Vec()
        if not v.length_squared():
            return "측면", (0 if self.enraged() else self.SIDE_DEF)
        a = abs(_signed_angle(self.facing, v))
        if a <= self.FRONT_HALF_ARC:
            return "정면", self.FRONT_DEF[self.plates_left()]
        if a >= 180 - self.REAR_HALF_ARC:
            return "후면", self.REAR_DEF
        return "측면", (0 if self.enraged() else self.SIDE_DEF)

    def on_projectile_hit(self, pr):
        self.take_damage(pr.atk, pr.pos - pr.vel)     # 탄환이 날아온 쪽

    def take_damage(self, atk, src_pos=None):
        if self.dying or self.remove:
            return
        zone, d = self.zone_defense(src_pos)
        self.last_zone = f"{zone} def{fmt(d)}"
        if zone == "정면":
            self.damage_armor(atk)
        self.lose_hp(calc_damage(atk, d))

    def damage_armor(self, atk):
        """정면 피해(def 적용 전)를 남은 장갑판 중 맨 앞 장에 누적"""
        for p in self.plates:
            if p.active:
                p.damage(atk, float("inf"))
                if not p.active:
                    self.on_plate_broken()
                return

    def break_plate(self):
        """구조물 충돌: 장갑판 1장 즉시 파괴"""
        for p in self.plates:
            if p.active:
                p.dur, p.disabled_t = 0, float("inf")
                self.on_plate_broken()
                return

    def on_plate_broken(self):
        left = self.plates_left()
        self.game.text(self.pos + Vec(0, -tiles(1.6)), f"장갑판 파괴! (남은 {left}장)", YELLOW)
        if left == 0:
            self.game.text(self.pos + Vec(0, -tiles(2.1)), "광폭화!", RED)
            self.charge_cd_t = min(self.charge_cd_t, self.RAGE_CD)

    # ---------- 갱신 ----------
    def tick(self, dt):
        if not self.charging:
            self.charge_cd_t = max(0.0, self.charge_cd_t - dt)

    def player_gap(self):
        """본체 가장자리 ~ 플레이어 가장자리 거리"""
        p = self.game.player
        r = self.body_rect()
        near = Vec(clamp(p.pos.x, r.left, r.right), clamp(p.pos.y, r.top, r.bottom))
        return max(0.0, p.pos.distance_to(near) - p.radius)

    def update_target(self):
        player = self.game.player
        d = self.pos.distance_to(player.pos)
        if self.target is None and d <= tiles(self.DETECT_RANGE):
            self.target = player
            self.game.text(self.pos + Vec(0, -tiles(1.6)), "발견!", ORANGE)
        elif self.target is not None and d > tiles(self.LOSE_RANGE):
            self.target = None

    def act(self, dt):
        if self.charging:
            self.charge_step(dt)
            return
        if self.state == "warn":
            self.update_warn(dt)
            return
        self.update_target()
        ready = self.charge_cd_t <= 0
        if self.target is not None:
            if ready and self.player_gap() <= tiles(self.CHARGE_START):
                self.start_warn(False)
            else:
                self.chase(dt)
        else:
            base_gap = _rect_gap(self.body_rect(), self.game.base.rect)
            if ready and base_gap <= tiles(self.CHARGE_START):
                self.start_warn(True)
            else:
                self.advance(dt)

    def face(self, v):
        if v.length_squared():
            self.facing = v.normalize()

    def chase(self, dt):
        """돌진 쿨타임 중: 추격하며 근접 공격"""
        player = self.game.player
        if self.player_gap() > tiles(self.rng):
            self.face(player.pos - self.pos)
            self.move_toward(player.pos, dt, self.half + player.radius)
        elif self.attack_timer >= 1 / self.aspd:
            self.attack_timer = 0.0
            self.face(player.pos - self.pos)
            self.game.hit_player(self.atk)

    def advance(self, dt):
        """거점으로 진격 (거점 앞에서는 돌진 쿨타임이 돌 때까지 대기)"""
        target = self.game.base.nearest_point(self.pos)
        self.face(target - self.pos)
        self.move_toward(target, dt, self.half + tiles(0.1))

    # ---------- 돌진 ----------
    def aim_point(self):
        if self.aim_base:
            return self.game.base.nearest_point(self.pos)
        return Vec(self.game.player.pos)

    def start_warn(self, at_base):
        self.state, self.warn_t, self.aim_base = "warn", 0.0, at_base
        self.face(self.aim_point() - self.pos)

    def warn_locked(self):
        return self.state == "warn" and self.warn_t >= self.warn_time() - self.LOCK_TIME

    def update_warn(self, dt):
        """예고 중에는 정지. 대상을 계속 조준하다가 마지막 0.5초는 방향 고정"""
        self.warn_t += dt
        if not self.warn_locked():
            self.face(self.aim_point() - self.pos)
        if self.warn_t >= self.warn_time():
            self.state, self.charging = "charge", True
            self.charge_dir = Vec(self.facing)
            self.charge_travel = 0.0

    def end_charge(self, stun=0.0, msg=None):
        self.charging, self.state = False, "move"
        self.charge_cd_t = self.charge_cooldown()
        if stun > 0:
            self.stun_t = stun           # 자기 기절 (저지 불가 예외라 apply_stun을 거치지 않음)
            self.game.text(self.pos + Vec(0, -tiles(1.6)), msg or "기절!", YELLOW)

    def charge_step(self, dt):
        game, player = self.game, self.game.player
        step = min(spd_px(self.CHARGE_SPD) * dt, tiles(self.CHARGE_DIST) - self.charge_travel)
        new_pos = self.pos + self.charge_dir * step
        rect = self.body_rect(new_pos)
        # 1) 맵 경계: 기절 1.5초, 장갑판은 안 깨짐
        if not FIELD.contains(rect):
            self.end_charge(self.EDGE_STUN, "벽 충돌! 기절")
            return
        # 2) 구조물: 즉시 파괴 + 장갑판 1장 파괴 + 기절
        hit = [s for s in game.structures.values() if s.rect.colliderect(rect)]
        if hit:
            for s in hit:
                game.destroy_structure(s)
            self.break_plate()
            self.end_charge(self.RAGE_STRUCT_STUN if self.enraged() else self.STRUCT_STUN,
                            "구조물 충돌! 기절")
            return
        # 3) 거점: 피해 + 기절, 장갑판은 안 깨짐
        if rect.colliderect(game.base.rect):
            game.hit_base(self.BASE_ATK, game.base.nearest_point(new_pos))
            self.end_charge(self.BASE_STUN, "거점 충돌! 기절")
            return
        self.pos = new_pos
        self.charge_travel += step
        # 4) 플레이어: 피해 + 넉백, 그 자리에서 멈춤 (좀비는 통과)
        if circle_hits_rect(player.pos, player.radius, rect):
            game.hit_player(self.CHARGE_ATK)
            player.knockback(self.charge_dir, self.KNOCKBACK)
            self.end_charge()
        elif self.charge_travel >= tiles(self.CHARGE_DIST) - 1e-6:
            self.end_charge()            # 최대 거리 지점에서 멈춤

    # ---------- 그리기 ----------
    def draw(self, surf, font, show_range):
        rect = self.body_rect()
        if self.dying:
            k = 1 - self.death_t / DEATH_ANIM_TIME
            pygame.draw.rect(surf, (80, 85, 100), rect.inflate(-rect.w * (1 - k), -rect.h * (1 - k)))
            return
        if show_range:
            pygame.draw.circle(surf, (60, 70, 90), self.pos, tiles(self.DETECT_RANGE), 1)
            pygame.draw.circle(surf, (50, 55, 70), self.pos, tiles(self.LOSE_RANGE), 1)
            pygame.draw.rect(surf, (90, 80, 60), rect.inflate(tiles(self.CHARGE_START) * 2,
                                                              tiles(self.CHARGE_START) * 2), 1, border_radius=8)
            for a in (self.FRONT_HALF_ARC, -self.FRONT_HALF_ARC,
                      180 - self.REAR_HALF_ARC, -(180 - self.REAR_HALF_ARC)):
                pygame.draw.line(surf, (110, 110, 130), self.pos, self.pos + self.facing.rotate(a) * tiles(2.2), 1)
        # 돌진 예고 경로 (폭 = 본체 폭, 길이 = 최대 돌진 거리)
        if self.state == "warn":
            perp = self.facing.rotate(90) * self.half
            end = self.pos + self.facing * tiles(self.CHARGE_DIST)
            pts = [self.pos + perp, end + perp, end - perp, self.pos - perp]
            if self.warn_locked():
                _draw_alpha_polygon(surf, pts, (230, 80, 60, 70), (240, 90, 70))
            else:
                _draw_alpha_polygon(surf, pts, (240, 200, 70, 45), (240, 200, 70))
        if self.stun_t > 0:
            color = (230, 230, 230)
        elif self.enraged():
            color = (210, 80, 70)
        else:
            color = self.COLOR
        _draw_square_body(self, surf, font, color)
        if self.charging:
            pygame.draw.rect(surf, YELLOW, rect.inflate(6, 6), 3, border_radius=8)
        # 바라보는 방향 + 정면 장갑판
        pygame.draw.line(surf, WHITE, self.pos, self.pos + self.facing * self.half * 0.9, 3)
        perp = self.facing.rotate(90)
        front = self.pos + self.facing * (self.half + 5)
        for i, p in enumerate(self.plates):
            c = front + perp * (i - 1) * tiles(0.6)
            a, b = c - perp * tiles(0.25), c + perp * tiles(0.25)
            if p.active:
                pygame.draw.line(surf, (215, 225, 240), a, b, 6)
            else:
                pygame.draw.line(surf, (70, 70, 80), a, b, 2)
        # 상태 표시 (테스트용)
        info = [f"장갑판 {self.plates_left()}장"]
        if self.stun_t > 0:
            info.append(f"기절 {self.stun_t:.1f}")
        elif self.charge_cd_t > 0:
            info.append(f"돌진 쿨 {self.charge_cd_t:.1f}")
        if self.last_zone:
            info.append(self.last_zone)
        img = font.render("  ".join(info), True, WHITE)
        surf.blit(img, img.get_rect(center=(rect.centerx, rect.bottom + 10)))


# 전체 몬스터 목록 (소환 키 배치는 main.py의 SPAWN_KEYS)
MONSTER_TYPES = [
    MeleeBaseBasic, Armored, Transport, RangedBaseBasic, Artillery, Sniper,
    MeleePlayerBasic, Suicide, Breaker, RangedPlayerBasic, MachineGun, PuddleThrower,
]
BOSS_TYPES = [TransportBoss, ToxicNest, NestSplit, IronCrusher]     # 무작위 소환(Space)에서는 제외


def print_stat_table():
    """모든 몬스터 스탯을 표로 출력"""
    cols = ("hp", "atk", "aspd", "defense", "spd", "rng")
    print(f"{'몬스터':<14}{'대상':<6}{'사거리':<6}" + "".join(f"{c:>8}" for c in cols))
    for cls in MONSTER_TYPES + BOSS_TYPES:
        s = cls.STATS
        print(f"{cls.NAME:<14}{('거점' if cls.TARGET == 'base' else '플레이어'):<6}"
              f"{('원거리' if cls.RANGED else '근거리'):<6}"
              + "".join(f"{fmt(getattr(s, c)):>8}" for c in cols))


if __name__ == "__main__":
    print_stat_table()
