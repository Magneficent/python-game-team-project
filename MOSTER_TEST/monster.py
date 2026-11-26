"""
몬스터(좀비) - '몬스터 기획.txt' 기준 일반 몬스터 12종
(HP 수치 / 도발 / 보스는 기획 보류로 제외. 따로 적히지 않은 스탯은 임시 규칙대로 모두 1)

몬스터는 self.game(main.Game)을 통해 거점/플레이어/구조물에 접근한다.
python monster.py  -> 모든 몬스터 스탯을 표로 출력
"""
import random
from dataclasses import dataclass

import pygame

from common import (Vec, TILE, FIELD, RED, WHITE, YELLOW, GRID, KNOCKBACK_TIME,
                    Projectile, Shell, calc_damage, clamp, clamp_to_field, fmt, spd_px, tiles)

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
    def take_damage(self, atk):
        if self.dying or self.remove:
            return
        dmg = calc_damage(atk, self.defense)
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
    IMMUNE = frozenset({"taunt"})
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


class Artillery(Monster):
    # ---- 정보 ----
    NAME, LABEL, COLOR = "포격형", "포격", (240, 170, 60)
    TARGET, RANGED = "base", True
    RADIUS_TILES = 0.35
    # ---- 스탯 ----
    STATS = Stats(hp=1, atk=1, aspd=1, defense=1, spd=1, rng=8)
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

    def act(self, dt):
        if self.fuse_t is None:
            if self.dist_to_target() <= tiles(self.rng):
                self.fuse_t = 0.0        # 자폭 준비 시작(정지)
            else:
                self.move_toward(self.target_point(), dt, tiles(self.rng))
        else:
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
            if self.game.blocking_structure(self.pos + self.charge_dir * step, self.radius):
                self.end_charge()            # 구조물에 부딪히면 돌진 종료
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
                return
        super().act(dt)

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


# 전체 몬스터 목록 (소환 키 배치는 main.py의 SPAWN_KEYS)
MONSTER_TYPES = [
    MeleeBaseBasic, Armored, Transport, RangedBaseBasic, Artillery, Sniper,
    MeleePlayerBasic, Suicide, Breaker, RangedPlayerBasic, MachineGun, PuddleThrower,
]


def print_stat_table():
    """모든 몬스터 스탯을 표로 출력"""
    cols = ("hp", "atk", "aspd", "defense", "spd", "rng")
    print(f"{'몬스터':<14}{'대상':<6}{'사거리':<6}" + "".join(f"{c:>8}" for c in cols))
    for cls in MONSTER_TYPES:
        s = cls.STATS
        print(f"{cls.NAME:<14}{('거점' if cls.TARGET == 'base' else '플레이어'):<6}"
              f"{('원거리' if cls.RANGED else '근거리'):<6}"
              + "".join(f"{fmt(getattr(s, c)):>8}" for c in cols))


if __name__ == "__main__":
    print_stat_table()
