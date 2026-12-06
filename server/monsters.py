"""몬스터 (서버 전용). 이동·목표 선택·공격 같은 '두뇌'를 계산한다.

- '몬스터 기획.txt' 기준 일반 몬스터 12종 + 보스(생체 전함, 독성 둥지 + 둥지 분열체, 철갑 파쇄자).
  MOSTER_TEST/monster.py(pygame 테스트)의 로직을 서버용으로 옮긴 것.
- 모든 좌표·거리는 타일 단위 (1rng = 1타일, 1spd = 1초당 0.5타일).
- 몬스터는 self.field(battlefield.Battlefield)를 통해 거점·구조물·플레이어에 접근한다.
- 클라이언트는 state.monsters로 받은 [id, kind, x, y, hp, flags, aim]을 그리기만 한다.
  보스 추가 정보는 boss_info() -> state.bosses, 돌진 경로는 lanes() -> state.lanes,
  산성 분출 부채꼴은 cones() -> state.cones.
- 따로 적히지 않은 스탯은 기획서 임시 규칙대로 모두 1. 기획에 없는 값은 임시값.
- HP / def는 고정값이 아니라 웨이브의 기준 공격력 A로 계산한다 (server/balance.py, 기획서 '밸런스 규칙').
    def = DEF_RATIO × A,  HP = HITS × (A - def)   (보스는 × 인원 수)
  A는 몬스터가 생길 때의 field.wave로 정해진다.
- 공격력(atk)은 기획서 값 그대로. 플레이어에게 줄 때만 battlefield가 × H/100을 붙인다.
- 도발은 추후 구현 (can_be_taunted로 면역 여부만 제공).
  거점 공격 일반 몬스터 6종은 모두 도발 무시 (IMMUNE에 'taunt').
"""

import functools
import math
import random
from dataclasses import dataclass

from common import protocol as P
from server.balance import calc_damage, wave_a
from server.geom import Box, Vec

# ---------------------------------------------------------------
# 기획서 공통 규칙
# ---------------------------------------------------------------
KNOCKBACK_TIME = 0.25  # 넉백이 진행되는 시간(초, 테스트용 값)


def spd_tiles(spd):
    """spd -> 초당 타일 (1spd = 1초당 0.5타일)"""
    return spd * 0.5


@dataclass(frozen=True)
class Stats:
    """몬스터 기본 스탯 (통합 규칙 단위). HP / def는 웨이브로 계산하므로 여기 없음"""

    atk: float  # 공격력 (기획서 값. 플레이어에게는 × H/100)
    aspd: float  # 공격속도 (1초당 공격 횟수)
    spd: float  # 이동속도 (1spd = 1초당 0.5타일)
    rng: float  # 공격사거리 (1rng = 1타일)


class Monster:
    """
    모든 몬스터의 공통 로직.
    새 몬스터는 아래 '정보 / 스탯 / 특수 수치' 블록만 채우고, 필요한 행동만 덮어쓴다.
    """

    # ---- 정보 ----
    KIND = None  # protocol.MK_xxx (클라이언트가 이 값으로 모양을 고름)
    TARGET = "base"  # 'base'(거점 공격) | 'player'(플레이어 공격)
    RANGED = False  # 원거리 여부
    RADIUS = 0.35  # 몸 반지름(타일)
    HEAVY = False  # True면 다른 몬스터/구조물에 밀리지 않음(보스)

    # ---- 스탯 ----
    STATS = Stats(atk=1, aspd=1, spd=1, rng=1)
    IMMUNE = frozenset()  # 무시하는 상태이상: 'slow' | 'knockback' | 'stun' | 'taunt'
    # ---- 밸런스 (웨이브 기준 공격력 A에 대한 비율) ----
    DEF_RATIO = 0.2  # def = DEF_RATIO × A
    HITS = 1  # 기준 공격력으로 잡는 데 필요한 기본 공격 횟수 -> HP = HITS × (A - def)
    BOSS = False  # True면 HP × 인원 수
    GIVES_GOLD = True  # False면 처치해도 골드 없음 (보스, 보스가 소환한 몬스터)

    def __init__(self, field, mid, pos):
        self.field = field
        self.id = mid
        self.pos = Vec(pos)
        self.radius = self.RADIUS
        s = self.STATS
        self.atk = s.atk
        self.aspd = s.aspd
        self.spd = s.spd
        self.rng = s.rng
        self.wave = field.wave  # 생길 때의 웨이브 (이후 웨이브가 바뀌어도 스탯은 그대로)
        self.wave_a = wave_a(self.wave)
        self.defense = self.DEF_RATIO * self.wave_a
        self.max_hp = self.hp = self.base_hp() * self.hp_mul()
        self.gives_gold = self.GIVES_GOLD

        self.attack_timer = 1 / self.aspd  # 등장 직후 바로 공격 가능
        self.remove = False  # True가 되면 battlefield가 목록에서 뺌

        self.stun_t = 0.0
        self.slow_t = 0.0
        self.slow_mul = 1.0
        self.kb_vel = Vec()
        self.kb_t = 0.0
        self.blocked_by = None  # 이동을 막고 있는 구조물

    # ---------- 밸런스 ----------
    def base_hp(self):
        """인원 배율 전 HP = HITS × (A - def)"""
        return self.HITS * (self.wave_a - self.defense)

    def hp_mul(self):
        """보스는 HP × 인원 수 (최소 1)"""
        return max(1, len(self.field.players)) if self.BOSS else 1

    # ---------- 대상 ----------
    def target_player(self):
        """가장 가까운 살아 있는 플레이어 (없으면 None)"""
        return self.field.nearest_player(self.pos)

    def target_point(self):
        """공격 목표 지점 (플레이어 공격인데 플레이어가 없으면 None)"""
        if self.TARGET == "base":
            return self.field.base.nearest_point(self.pos)
        p = self.target_player()
        return None if p is None else Vec(p.x, p.y)

    def dist_to_target(self):
        t = self.target_point()
        return None if t is None else self.pos.distance_to(t)

    # ---------- 상태이상 (저지 불가 처리) ----------
    def _immune(self, kind):
        if kind in self.IMMUNE:
            self.field.notice(self.pos, P.NOTICE_UNSTOPPABLE)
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
        self.kb_vel = direction.normalize() * dist_tiles / KNOCKBACK_TIME
        self.kb_t = KNOCKBACK_TIME

    def can_be_taunted(self):
        """도발은 추후 구현 - 면역 여부만 제공"""
        return "taunt" not in self.IMMUNE

    # ---------- 피해 / 사망 ----------
    def hit_test(self, bullet):
        """플레이어 탄환이 이 몬스터에 맞았는지"""
        return bullet.pos.distance_to(self.pos) <= self.radius + bullet.radius

    def on_bullet_hit(self, bullet):
        self.take_damage(bullet.atk, bullet.pos - bullet.vel)  # 탄환이 날아온 쪽

    def take_damage(self, atk, src_pos=None):
        """src_pos = 피해가 날아온 위치 (방향별 방어력을 쓰는 몬스터용, 없으면 None)"""
        if self.remove:
            return
        self.lose_hp(calc_damage(atk, self.defense))

    def lose_hp(self, dmg):
        """방어력 계산이 끝난 피해를 체력에서 뺀다"""
        if self.remove:
            return
        self.hp -= dmg
        self.field.damage_event(P.DMG_MONSTER, self.pos, dmg)
        if self.hp <= 1e-9:
            # 사망 모션은 클라이언트가 monster_death 이벤트를 받아 재생
            self.remove = True
            self.field.on_monster_killed(self)
            self.on_death()

    def on_death(self):
        pass

    # ---------- 갱신 ----------
    def update(self, dt):
        self.attack_timer += dt
        self.tick(dt)
        if self.kb_t > 0:
            self.pos = self.pos + self.kb_vel * dt
            self.kb_t -= dt
        elif self.stun_t > 0:
            self.stun_t -= dt
        else:
            self.slow_t = max(0.0, self.slow_t - dt)
            self.act(dt)
        self.field.clamp_to_map(self.pos, self.radius)

    def tick(self, dt):
        """상태와 상관없이 매 틱 흐르는 타이머용"""

    def speed(self):
        """초당 타일"""
        return spd_tiles(self.spd) * (self.slow_mul if self.slow_t > 0 else 1.0)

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
        s = self.field.blocking_structure(new_pos, self.radius)
        if s:
            self.blocked_by = s
            self.on_blocked(s)
        else:
            self.blocked_by = None
            self.pos = new_pos

    def structure_ahead(self, end):
        """현재 위치 -> end 까지 몸이 지나갈 경로를 막는 구조물 중
        사거리(rng) 안에 들어온 가장 가까운 것 (없으면 None)"""
        if self.pos.distance_to(end) < 1e-6:
            return None
        best, best_d = None, self.rng
        for s in self.field.structures.values():
            if s.box.inflate(self.radius).clip_segment(self.pos, end) is None:
                continue
            d = self.pos.distance_to(s.box.nearest_point(self.pos))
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
            self.field.add_bullet(self.pos, s.box.center - self.pos, self.rng + 3, self.atk,
                                  "structure", self.KIND)  # fmt: skip
        else:
            self.field.hit_structure(s, self.atk)

    def act(self, dt):
        """기본 행동: 사거리 밖이면 접근, 안이면 정지 후 공격"""
        target = self.target_point()
        if target is None:
            return
        if self.pos.distance_to(target) > self.rng:
            self.move_toward(target, dt, self.rng)
        elif self.attack_timer >= 1 / self.aspd:
            self.attack_timer = 0.0
            self.attack()

    def attack(self):
        target = self.target_point()
        if target is None:
            return
        if self.RANGED:
            self.field.add_bullet(self.pos, target - self.pos, self.rng + 3, self.atk,
                                  self.TARGET, self.KIND)  # fmt: skip
        elif self.TARGET == "base":
            self.field.hit_base(self.atk, target)
        else:
            self.field.hit_player(self.target_player(), self.atk)

    # ---------- state 메시지 ----------
    def flags(self):
        f = 0
        if self.stun_t > 0:
            f |= P.MF_STUN
        if self.slow_t > 0:
            f |= P.MF_SLOW
        return f

    def aim(self):
        """돌진·연사 방향(도). 필요 없으면 None"""
        return None

    def lanes(self):
        """state.lanes에 들어갈 돌진 경로 줄들 (없으면 빈 목록)"""
        return []

    def cones(self):
        """state.cones에 들어갈 부채꼴 줄들 (없으면 빈 목록)"""
        return []

    def state_row(self):
        """state 메시지에 들어갈 한 줄: [id, kind, x, y, hp, flags, aim]"""
        a = self.aim()
        return [self.id, self.KIND, round(self.pos.x, 2), round(self.pos.y, 2),
                round(max(self.hp, 0), 2), self.flags(), None if a is None else round(a)]  # fmt: skip


def _lane_row(mid, start, end, width, style):
    """state.lanes 한 줄: [id, sx, sy, ex, ey, width, style]"""
    return [mid, round(start.x, 2), round(start.y, 2), round(end.x, 2), round(end.y, 2),
            round(width, 2), style]  # fmt: skip


# ---------------- 거점 공격 / 근거리 ----------------
class MeleeBaseBasic(Monster):
    KIND = P.MK_BASE_MELEE
    TARGET, RANGED = "base", False
    RADIUS = 0.35
    STATS = Stats(atk=1, aspd=1, spd=1, rng=1)
    IMMUNE = frozenset({"taunt"})  # 거점 공격 몬스터는 도발 무시


class Armored(Monster):
    KIND = P.MK_ARMORED
    TARGET, RANGED = "base", False
    RADIUS = 0.42
    STATS = Stats(atk=1, aspd=1, spd=1, rng=1)
    IMMUNE = frozenset({"slow", "knockback", "stun", "taunt"})  # 저지 불가
    DEF_RATIO, HITS = 0.7, 14  # 높은 방어력: 기본형의 약 14배를 버팀


class Transport(Monster):
    KIND = P.MK_TRANSPORT
    TARGET, RANGED = "base", False
    RADIUS = 0.45
    STATS = Stats(atk=1, aspd=1, spd=5, rng=1)
    IMMUNE = frozenset({"taunt"})  # 거점 공격 몬스터는 도발 무시
    # ---- 특수 수치 ----
    ARRIVAL_ATK = 10  # 거점/구조물 도달 시 큰 피해
    SPAWN_TYPE = MeleeBaseBasic  # 스폰하는 몬스터 (거점을 향해 진격)
    SPAWN_COUNT = 5  # 스폰 수

    def spawn_children(self):
        for _ in range(self.SPAWN_COUNT):
            offset = Vec(random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6))
            self.field.queue_spawn(self.SPAWN_TYPE, self.pos + offset)

    def act(self, dt):
        # 거점(또는 구조물)에 도달하기 전까지는 공격하지 않음
        target = self.target_point()
        if self.pos.distance_to(target) <= self.radius:
            self.field.hit_base(self.ARRIVAL_ATK, target)
            self.spawn_children()
            self.remove = True  # 피해를 주고 사라짐
        else:
            self.move_toward(target, dt)

    def on_blocked(self, s):
        """구조물에 도달해도 거점과 같은 로직: 큰 피해 후 사라지고 5마리 스폰"""
        self.field.hit_structure(s, self.ARRIVAL_ATK)
        self.spawn_children()
        self.remove = True

    def on_death(self):
        self.spawn_children()


# ---------------- 거점 공격 / 원거리 ----------------
class RangedBaseBasic(Monster):
    KIND = P.MK_BASE_RANGED
    TARGET, RANGED = "base", True
    RADIUS = 0.35
    STATS = Stats(atk=1, aspd=1, spd=1, rng=5)
    IMMUNE = frozenset({"taunt"})  # 거점 공격 몬스터는 도발 무시


class Artillery(Monster):
    KIND = P.MK_ARTILLERY
    TARGET, RANGED = "base", True
    RADIUS = 0.35
    STATS = Stats(atk=1, aspd=1, spd=1, rng=8)
    IMMUNE = frozenset({"taunt"})  # 거점 공격 몬스터는 도발 무시
    # ---- 특수 수치 ----
    BLAST_RADIUS = 2  # 범위 피해 반경(타일)

    def attack(self):
        self.field.add_lob(self.pos, self.target_point(), self.atk, self.BLAST_RADIUS, P.LOB_BLAST)

    def attack_structure(self, s):
        self.field.add_lob(self.pos, s.box.center, self.atk, self.BLAST_RADIUS, P.LOB_BLAST)


class Sniper(Monster):
    KIND = P.MK_SNIPER
    TARGET, RANGED = "base", True
    RADIUS = 0.35
    STATS = Stats(atk=8, aspd=1, spd=1, rng=12)
    IMMUNE = frozenset({"taunt"})  # 거점 공격 몬스터는 도발 무시

    def attack(self):
        self.field.sniper_shot(self.pos, self.target_point(), self.atk)

    def attack_structure(self, s):
        self.field.sniper_shot(self.pos, s.box.center, self.atk)


# ---------------- 플레이어 공격 / 근거리 ----------------
class MeleePlayerBasic(Monster):
    KIND = P.MK_PLAYER_MELEE
    TARGET, RANGED = "player", False
    RADIUS = 0.35
    STATS = Stats(atk=1, aspd=1, spd=1, rng=1)


class Suicide(Monster):
    KIND = P.MK_SUICIDE
    TARGET, RANGED = "player", False
    RADIUS = 0.35
    STATS = Stats(atk=7, aspd=1, spd=3, rng=1)  # atk = 자폭 피해
    # ---- 특수 수치 ----
    FUSE_TIME = 2.0  # 자폭까지 딜레이(초)
    FUSE_SPEED_MUL = 0.5  # 딜레이 중 추격 속도 배율(기본 이동속도의 절반, 임시값)
    BLAST_RADIUS = 2  # 폭발 반경(타일)

    def __init__(self, field, mid, pos):
        super().__init__(field, mid, pos)
        self.fuse_t = None
        self.exploded = False
        self.blocked_fuse = False  # 구조물에 막혀서 자폭을 시작했는지

    def explode(self):
        if self.exploded:
            return
        self.exploded = True
        # 폭발은 플레이어와 몬스터 모두에게 적용 (구조물에 막혀 자폭한 경우 구조물에도)
        self.field.queue_explosion(self.pos, self.BLAST_RADIUS, self.atk, self,
                                   self.blocked_fuse, "suicide")  # fmt: skip

    def on_blocked(self, s):
        """구조물에 막히면 그 자리에서 2초 뒤 자폭 (누군가를 추적하지 않음)"""
        if self.fuse_t is None:
            self.fuse_t = 0.0
            self.blocked_fuse = True

    def speed(self):
        s = super().speed()
        return s * self.FUSE_SPEED_MUL if self.fuse_t is not None else s

    def act(self, dt):
        if self.fuse_t is None:
            target = self.target_point()
            if target is None:
                return
            if self.pos.distance_to(target) <= self.rng:
                self.fuse_t = 0.0  # 자폭 준비 시작
            else:
                self.move_toward(target, dt, self.rng)
        else:
            if not self.blocked_fuse:
                # 딜레이 동안 느려진 속도로 플레이어 추격 (구조물에 막혀 자폭 중이면 제자리)
                p = self.target_player()
                if p is not None:
                    self.move_toward(Vec(p.x, p.y), dt, self.radius + p.radius)
            self.fuse_t += dt
            if self.fuse_t >= self.FUSE_TIME:
                self.explode()
                self.remove = True

    def on_death(self):
        self.explode()  # 처치당하면 그 자리에서 즉시 폭발

    def flags(self):
        return super().flags() | (P.MF_FUSE if self.fuse_t is not None else 0)


class Breaker(Monster):
    KIND = P.MK_BREAKER
    TARGET, RANGED = "player", False
    RADIUS = 0.4
    STATS = Stats(atk=2, aspd=1, spd=1, rng=1)
    DEF_RATIO, HITS = 0.4, 2  # 장갑형보다 낮고 기본형보다 높은 방어력
    # ---- 특수 수치 ----
    CHARGE_ATK = 5  # 돌진 공격 피해 (플레이어 / 거점 / 구조물 같음)
    CHARGE_START = 2  # 돌진 시작 거리(rng)
    CHARGE_SPD = 4  # 돌진 속도(spd)
    CHARGE_DIST = 8  # 돌진 최대 거리(타일)
    CHARGE_CD = 6.0  # 돌진이 끝나고 쿨타임(초)
    KNOCKBACK = 5  # 넉백 거리(타일)

    def __init__(self, field, mid, pos):
        super().__init__(field, mid, pos)
        self.charging = False
        self.charge_dir = Vec()
        self.charge_travel = 0.0
        self.charge_start = Vec(self.pos)  # 돌진 시작 지점 (경로 표시용)
        self.charge_cd_t = 0.0

    def tick(self, dt):
        if not self.charging:
            self.charge_cd_t = max(0.0, self.charge_cd_t - dt)

    def end_charge(self):
        self.charging = False
        self.charge_cd_t = self.CHARGE_CD

    def act(self, dt):
        if self.charging:
            self.charge_step(dt)
            return
        player = self.target_player()
        if player is None:
            return
        to_player = Vec(player.x, player.y) - self.pos
        if self.charge_cd_t <= 0 and 0 < to_player.length() <= self.CHARGE_START:
            self.charging = True
            self.charge_dir = to_player.normalize()
            self.charge_travel = 0.0
            self.charge_start = Vec(self.pos)
            return
        super().act(dt)

    def charge_step(self, dt):
        step = min(spd_tiles(self.CHARGE_SPD) * dt, self.CHARGE_DIST - self.charge_travel)
        new_pos = self.pos + self.charge_dir * step
        # 거점/구조물에 부딪히면 돌진 피해를 똑같이 주고 충돌 지점에서 멈춤
        s = self.field.blocking_structure(new_pos, self.radius)
        if s:
            self.field.hit_structure(s, self.CHARGE_ATK)
            self.end_charge()
            return
        if self.field.base.circle_hits(new_pos, self.radius):
            self.field.hit_base(self.CHARGE_ATK, self.field.base.nearest_point(new_pos))
            self.end_charge()
            return
        self.pos = new_pos
        self.charge_travel += step
        for p in self.field.alive_players():
            if self.pos.distance_to((p.x, p.y)) <= self.radius + p.radius:
                self.field.hit_player(p, self.CHARGE_ATK)
                self.field.knockback_player(p, self.charge_dir, self.KNOCKBACK)
                self.end_charge()  # 충돌 지점에서 멈춤
                return
        inner = self.field.map_box.inflate(-self.radius)
        if self.charge_travel >= self.CHARGE_DIST - 1e-6 or not inner.contains(self.pos):
            self.end_charge()  # 최대 사거리 지점에서 멈춤

    def flags(self):
        return super().flags() | (P.MF_CHARGE if self.charging else 0)

    def aim(self):
        return self.charge_dir.angle() if self.charging else None

    def lanes(self):
        """돌진 중에는 돌진 시작 지점 ~ 최대 사거리 지점을 몸 폭으로 표시"""
        if not self.charging:
            return []
        end = self.charge_start + self.charge_dir * self.CHARGE_DIST
        return [_lane_row(self.id, self.charge_start, end, self.radius * 2, P.LANE_CHARGE)]


# ---------------- 플레이어 공격 / 원거리 ----------------
class RangedPlayerBasic(Monster):
    KIND = P.MK_PLAYER_RANGED
    TARGET, RANGED = "player", True
    RADIUS = 0.35
    STATS = Stats(atk=1, aspd=1, spd=1, rng=5)


class MachineGun(Monster):
    KIND = P.MK_MACHINE_GUN
    TARGET, RANGED = "player", True
    RADIUS = 0.35
    STATS = Stats(atk=1.2, aspd=3, spd=1, rng=5)  # aspd = 연발 중 사격 속도
    # ---- 특수 수치 ----
    BURST_TIME = 3.0  # 연발 지속시간(초)
    PAUSE_TIME = 1.0  # 연발 후 딜레이(초, aspd와 무관한 고정값)
    SPREAD_DEG = 20  # 부채꼴 전체 각도(도)
    BULLET_RANGE = 10  # 탄환 최대 사거리(rng)

    def __init__(self, field, mid, pos):
        super().__init__(field, mid, pos)
        self.state = "idle"  # idle -> burst -> pause -> idle
        self.state_t = 0.0
        self.next_shot = 0.0
        self.burst_target = None  # 구조물에 막혔을 때 연발 대상
        self.aim_dir = Vec(1, 0)

    def aim_target(self):
        s = self.burst_target
        if s is not None and s.hp > 0:
            return s.box.center, "structure"
        return self.target_point(), "player"

    def fire(self):
        point, hits = self.aim_target()
        if point is None:
            return
        aim = point - self.pos
        if not aim.length_squared():
            return
        self.aim_dir = aim.normalize()
        aim = aim.rotate(random.uniform(-self.SPREAD_DEG / 2, self.SPREAD_DEG / 2))
        self.field.add_bullet(self.pos, aim, self.BULLET_RANGE, self.atk, hits, self.KIND)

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
        target = self.target_point()
        if target is None:
            return
        if self.pos.distance_to(target) > self.rng:
            self.move_toward(target, dt, self.rng)
        else:
            self.state, self.state_t, self.next_shot = "burst", 0.0, 0.0
            self.act(0.0)  # 진입 즉시 첫 발

    def flags(self):
        return super().flags() | (P.MF_BURST if self.state == "burst" else 0)

    def aim(self):
        return self.aim_dir.angle() if self.state == "burst" else None


class PuddleThrower(Monster):
    KIND = P.MK_PUDDLE
    TARGET, RANGED = "player", True
    RADIUS = 0.35
    STATS = Stats(atk=1, aspd=1, spd=1, rng=5)  # atk = 장판 1회 피해
    # ---- 특수 수치 ----
    PUDDLE_RADIUS = 2  # 장판 반경(타일)
    PUDDLE_DURATION = 6.0  # 장판 지속시간(초)
    PUDDLE_TICK = 1.5  # 피해 간격(초)

    def attack(self):
        target = self.target_point()
        if target is not None:
            self.field.add_lob(self.pos, target, self.atk, self.PUDDLE_RADIUS, P.LOB_PUDDLE, self)


# ---------------- 보스 ----------------
class BossPart:
    """보스 부위(포격포 / 요격 포탑) 공통: 위치 / 내구도 / 무력화 / 연발 상태"""

    def __init__(self, name, offset, facing, hit_radius, durability):
        self.name = name
        self.offset = Vec(offset)  # 보스 중심 기준 위치(타일)
        self.facing = Vec(facing)  # 정면 방향(요격 포탑용)
        self.hit_radius = hit_radius
        self.max_dur = self.dur = durability
        self.disabled_t = 0.0
        self.enabled = True  # False = 솔로 모드에서 꺼진 요격 포탑 (작동·피격 안 함)
        self.timer = 0.0  # 포격포 공격 타이머
        self.state, self.state_t, self.next_shot = "idle", 0.0, 0.0  # 요격 포탑 연발 상태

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
                self.dur = self.max_dur  # 복구

    def state_code(self):
        if not self.enabled or not self.active:  # 꺼진 포탑도 무력화와 같은 회색으로 표시
            return P.TURRET_DISABLED
        return P.TURRET_BURST if self.state == "burst" else P.TURRET_IDLE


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

    KIND = P.MK_BOSS_TRANSPORT
    TARGET, RANGED = "base", False
    HALF = 1.5  # 본체 정사각형 반 변(타일) -> 3x3 타일 (임시값)
    RADIUS = 1.5  # 폭발 판정 / 밀어내기용 원 크기
    HEAVY = True
    STATS = Stats(atk=1, aspd=1, spd=1, rng=1)
    IMMUNE = frozenset({"slow", "knockback", "stun", "taunt"})  # 저지 불가
    DEF_RATIO, HITS, BOSS, GIVES_GOLD = 0.2, 100, True, False  # 솔로 기준 기본 공격 100대
    # ---- 특수 수치 (기획서에 수치가 없는 것은 임시값) ----
    STAGGER_TIME = 0.5  # 방어 시설 파괴 후 경직(초)
    PART_TO_BODY = 1 / 3  # 요격 포탑 피해 중 본체가 받는 비율
    PART_DISABLE_TIME = 5.0  # 요격 포탑 무력화 시간(초)
    # 포격포 (사거리 / 범위 피해 방식은 포격형과 같음, 피해를 받지 않음)
    CANNON_ATK = 1
    CANNON_ASPD = 0.25  # 느린 공격속도 (4초에 1발, 임시값)
    CANNON_RNG = Artillery.STATS.rng
    CANNON_BLAST = Artillery.BLAST_RADIUS
    SPORE_TYPE = MeleePlayerBasic
    SPORE_COUNT = 3  # 포탄 1발당 소환 수
    SPORE_CAP = 30  # 포탄으로 소환된 좀비 상한선
    # 요격 포탑 (공격 방식은 기관총형과 같음)
    TURRET_HITS = 4  # 요격 포탑 내구도 = 기본 공격 4대 분량 (4 × (A - def))
    TURRET_ARC = 100  # 정면 기준 전체 공격 각도(도)
    SOLO_TURRET_ARC = 180  # 솔로 모드: 진행 방향 기준 좌우 2기만 작동, 각도 확대 (임시값)
    TURRET_ATK = MachineGun.STATS.atk
    TURRET_ASPD = MachineGun.STATS.aspd
    TURRET_RNG = MachineGun.STATS.rng
    TURRET_BULLET_RANGE = MachineGun.BULLET_RANGE
    TURRET_SPREAD = MachineGun.SPREAD_DEG

    def __init__(self, field, mid, pos):
        super().__init__(field, mid, pos)
        self.stagger_t = 0.0
        self.spores = []  # 포탄으로 소환한 좀비 (상한선 계산용)
        self.cannon = BossPart("포격포", (0, 0), (0, 0), 0.45, 0)  # 위치 / 공격 타이머만 사용
        durability = self.TURRET_HITS * (self.wave_a - self.defense)
        self.turrets = [
            BossPart(name, d * self.HALF, d, 0.3, durability)
            for name, d in (("우", Vec(1, 0)), ("좌", Vec(-1, 0)), ("하", Vec(0, 1)), ("상", Vec(0, -1)))
        ]  # 순서 = state.boss.turrets 순서 (우·좌·하·상)
        # 솔로 모드(등장 시점 플레이어 1명 이하): 진행 방향 기준 좌우 2기만 작동
        self.turret_arc = self.TURRET_ARC
        if len(field.players) <= 1:
            self.turret_arc = self.SOLO_TURRET_ARC
            d = field.base.nearest_point(self.pos) - self.pos
            # 대각선이면 주된 이동 축 기준: 가로 이동 -> 상·하 면이 좌우, 세로 이동 -> 우·좌 면이 좌우
            off = (0, 1) if abs(d.x) >= abs(d.y) else (2, 3)
            for i in off:
                self.turrets[i].enabled = False

    def body_box(self, pos=None):
        return Box.centered(self.pos if pos is None else pos, self.HALF * 2, self.HALF * 2)

    # ---------- 피해 ----------
    def hit_test(self, bullet):
        if any(t.enabled and bullet.pos.distance_to(t.pos(self)) <= t.hit_radius + bullet.radius
               for t in self.turrets):
            return True
        return self.body_box().circle_hits(bullet.pos, bullet.radius)

    def on_bullet_hit(self, bullet):
        # 1) 각 면에 튀어나온 요격 포탑 (꺼진 포탑은 건너뜀)
        for t in self.turrets:
            if t.enabled and bullet.pos.distance_to(t.pos(self)) <= t.hit_radius + bullet.radius:
                self.hit_part(t, bullet.atk)
                return
        # 2) 본체 (포격포는 피해를 받지 않으므로 포격포 쪽으로 쏜 탄도 본체가 맞음)
        self.take_damage(bullet.atk)

    def hit_part(self, part, atk):
        dmg = calc_damage(atk, self.defense)
        was_active = part.active
        part.damage(dmg, self.PART_DISABLE_TIME)
        self.field.damage_event(P.DMG_PART, part.pos(self), dmg)
        if was_active and not part.active:
            self.field.notice(part.pos(self), P.NOTICE_PART_DISABLED)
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
        target = self.field.base.nearest_point(self.pos)
        d = target - self.pos
        dist = d.length()
        if dist > 1e-6:
            self.pos = self.pos + d / dist * min(self.speed() * dt, dist)
        box = self.body_box()
        # 방어 시설은 닿자마자 즉시 파괴 + 짧은 경직
        hit = [s for s in self.field.structures.values() if s.box.overlaps(box)]
        for s in hit:
            self.field.destroy_structure(s)
        if hit:
            self.stagger_t = self.STAGGER_TIME
        # 거점에 닿으면 거점 체력 전부 소실 -> 패배
        if box.inflate(0.05).overlaps(self.field.base):
            self.field.base_destroyed_by(self)

    # ---------- 포격포 ----------
    def alive_spores(self):
        self.spores = [m for m in self.spores if not m.remove]
        return len(self.spores)

    def update_cannon(self, dt):
        c = self.cannon
        c.timer += dt
        if c.timer < 1 / self.CANNON_ASPD:
            return
        player = self.target_player()
        if player is not None and self.pos.distance_to((player.x, player.y)) <= self.CANNON_RNG:
            c.timer = 0.0
            self.field.add_lob(self.pos, Vec(player.x, player.y), self.CANNON_ATK,
                               self.CANNON_BLAST, P.LOB_SPORE, self)  # fmt: skip

    def release_spores(self, pos):
        """포탄 착탄 후 좀비 소환. 상한선까지 SPORE_COUNT 이상 비어 있어야 소환"""
        if self.alive_spores() > self.SPORE_CAP - self.SPORE_COUNT:
            return
        for _ in range(self.SPORE_COUNT):
            p = pos + Vec(random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6))
            self.field.clamp_to_map(p, self.SPORE_TYPE.RADIUS)
            m = self.field.spawn(self.SPORE_TYPE, p)
            m.gives_gold = False  # 보스가 소환한 몬스터는 골드 없음
            self.spores.append(m)

    # ---------- 요격 포탑 ----------
    def turret_target(self, t):
        """포탑 정면 기준 각도·사거리 안의 가장 가까운 플레이어 (없으면 None)"""
        tp = t.pos(self)
        best, best_d = None, self.TURRET_RNG
        for p in self.field.alive_players():
            v = Vec(p.x, p.y) - tp
            d = v.length()
            if 0 < d <= best_d and abs(t.facing.angle_to(v)) <= self.turret_arc / 2:
                best, best_d = p, d
        return best

    def update_turret(self, t, dt):
        if not t.enabled or not t.active:
            return
        if t.state == "pause":
            t.state_t -= dt
            if t.state_t <= 0:
                t.state = "idle"
            return
        target = self.turret_target(t)
        if t.state == "idle":
            if target is None:
                return
            t.state, t.state_t, t.next_shot = "burst", 0.0, 0.0  # 락온
        if target is None:  # 락온이 풀리면 연발 중단
            t.state, t.state_t = "pause", MachineGun.PAUSE_TIME
            return
        t.state_t += dt
        while t.next_shot < MachineGun.BURST_TIME - 1e-6 and t.next_shot <= t.state_t:
            aim = (Vec(target.x, target.y) - t.pos(self)).rotate(
                random.uniform(-self.TURRET_SPREAD / 2, self.TURRET_SPREAD / 2))
            self.field.add_bullet(t.pos(self), aim, self.TURRET_BULLET_RANGE, self.TURRET_ATK,
                                  "player", self.KIND)  # fmt: skip
            t.next_shot += 1 / self.TURRET_ASPD
        if t.state_t >= MachineGun.BURST_TIME:
            t.state, t.state_t = "pause", MachineGun.PAUSE_TIME

    # ---------- state 메시지 ----------
    def flags(self):
        return super().flags() | (P.MF_STAGGER if self.stagger_t > 0 else 0)

    def boss_info(self):
        """state.boss 에 들어갈 추가 정보"""
        return {"id": self.id, "kind": self.KIND, "max_hp": round(self.max_hp, 2),
                "turrets": [t.state_code() for t in self.turrets]}  # fmt: skip


# ---------------- 보스 공용 ----------------
def _box_inside(inner, outer):
    """inner 사각형이 outer 안에 완전히 들어가는지"""
    return (inner.left >= outer.left - 1e-9 and inner.right <= outer.right + 1e-9
            and inner.top >= outer.top - 1e-9 and inner.bottom <= outer.bottom + 1e-9)  # fmt: skip


def _box_gap(a, b):
    """두 사각형 가장자리 사이 거리 (겹치면 0)"""
    dx = max(0.0, b.left - a.right, a.left - b.right)
    dy = max(0.0, b.top - a.bottom, a.top - b.bottom)
    return math.hypot(dx, dy)


def _is_solo(field):
    """솔로 모드: 보스가 등장하는 시점의 플레이어 수가 1명 이하 (생체 전함과 같은 판정)"""
    return len(field.players) <= 1


def _valid_player(field, p):
    """아직 접속해 있고 살아 있는 플레이어인지"""
    return p is not None and p.hp > 0 and field.players.get(p.id) is p


class SquareBody:
    """정사각형 몸통 보스 공용 (독성 둥지 / 둥지 분열체 / 철갑 파쇄자). HALF = 반 변(타일)"""

    HALF = 1.0

    def body_box(self, pos=None):
        return Box.centered(self.pos if pos is None else pos, self.HALF * 2, self.HALF * 2)

    def hit_test(self, bullet):
        return self.body_box().circle_hits(bullet.pos, bullet.radius)


# ---------------- 보스 2: 독성 둥지 ----------------
class AcidSprayer:
    """
    산성 분출 (독성 둥지 / 둥지 분열체 공용)
    - 쿨타임이 돌면 대상이 사거리 안에 들어왔을 때 2초 예고 시작
    - 예고 중에도 대상을 조준, 마지막 0.5초는 방향 고정 -> 부채꼴 안의 모든 플레이어에게 피해
    - 사거리는 본체 가장자리부터 잼. 좀비에게는 피해 없음. 분출 중에도 이동 가능
    """

    ACID_ARC = 100  # 부채꼴 전체 각도(도)
    ACID_RANGE = 3  # 사거리(rng, 본체 가장자리 기준)
    ACID_ATK = 5  # 피해
    ACID_WARN = 2.0  # 예고 시간(초)
    ACID_LOCK = 0.5  # 예고 중 마지막 방향 고정 시간(초)
    ACID_CD = 7.0  # 쿨타임(초)
    ACID_FLASH = 0.2  # 분출 순간 표시 시간(초, 연출용)

    def init_acid(self, first_cd):
        self.acid_cd = first_cd
        self.acid_t = None  # 예고 경과 시간 (None = 예고 중 아님)
        self.acid_dir = Vec(1, 0)
        self.acid_flash = 0.0
        self.acid_target = None

    def acid_reach(self):
        """몸 중심부터 부채꼴 끝까지 거리"""
        return self.HALF + self.ACID_RANGE

    def acid_cooldown(self):
        return self.ACID_CD

    def acid_blocked(self):
        """True면 지금은 예고를 시작하지 않음 (솔로 분열체용)"""
        return False

    def acid_locked(self):
        return self.acid_t is not None and self.acid_t >= self.ACID_WARN - self.ACID_LOCK

    def in_acid_reach(self, p):
        return self.pos.distance_to((p.x, p.y)) <= self.acid_reach() + p.radius

    def choose_acid_target(self):
        """예고를 시작할 대상 (기본: 사거리 안 가장 가까운 플레이어)"""
        p = self.field.nearest_player(self.pos)
        return p if p is not None and self.in_acid_reach(p) else None

    def on_acid_fired(self):
        pass

    def cancel_acid(self):
        self.acid_t = None
        self.acid_flash = 0.0

    def update_acid(self, dt):
        self.acid_flash = max(0.0, self.acid_flash - dt)
        if self.acid_t is None:
            self.acid_cd -= dt
            if self.acid_cd <= 0 and not self.acid_blocked():
                p = self.choose_acid_target()
                if p is not None:
                    self.acid_t, self.acid_target = 0.0, p  # 예고 시작
                    self.aim_acid()
            return
        self.acid_t += dt
        if not _valid_player(self.field, self.acid_target):  # 예고 중 대상이 죽거나 나가면 가장 가까운 플레이어
            self.acid_target = self.field.nearest_player(self.pos)
        if not self.acid_locked():
            self.aim_acid()  # 예고 중에도 조준 (마지막 0.5초는 고정)
        if self.acid_t >= self.ACID_WARN:
            self.fire_acid()
            self.acid_t = None
            self.acid_cd = self.acid_cooldown()
            self.on_acid_fired()

    def aim_acid(self):
        p = self.acid_target
        if p is not None:
            v = Vec(p.x, p.y) - self.pos
            if v.length_squared():
                self.acid_dir = v.normalize()

    def fire_acid(self):
        for p in self.field.alive_players():
            v = Vec(p.x, p.y) - self.pos
            d = v.length()
            if d <= self.acid_reach() + p.radius and (
                    d < 1e-6 or abs(self.acid_dir.angle_to(v)) <= self.ACID_ARC / 2):  # fmt: skip
                self.field.hit_player(p, self.ACID_ATK)
        self.acid_flash = self.ACID_FLASH

    def acid_flags(self):
        if self.acid_t is None:
            return 0
        return P.MF_WARN | (P.MF_LOCK if self.acid_locked() else 0)

    def cones(self):
        if self.acid_t is not None:
            style = P.CONE_LOCK if self.acid_locked() else P.CONE_WARN
        elif self.acid_flash > 0:
            style = P.CONE_FIRE
        else:
            return []
        return [[self.id, round(self.pos.x, 2), round(self.pos.y, 2), round(self.acid_dir.angle()),
                 self.ACID_ARC, round(self.acid_reach(), 2), style]]  # fmt: skip


class ToxicNest(AcidSprayer, SquareBody, Monster):
    """
    자폭형 강화 버전 보스 (자폭형 + 수송형)
    - 거점 중심 기준 시계 방향 나선 초계 -> 본체가 거점에 닿으면 거점 체력 전부 소실(패배)
      도발 / 넉백 / 기절 무시 (감속만 받음)
      (안전장치: 나선이 맵 밖으로 나가게 되면 회전 방향을 반대로 바꿈.
       지금 서버 맵은 거점이 왼쪽 가장자리라 나선이 거점 오른쪽 반원을 오가며 좁아짐)
    - 나선 경로 위 구조물은 접촉 즉시 파괴 + 0.5초 경직
    - 12초마다 자폭형 3마리 소환 (상한 12, 3마리 자리가 없으면 중단). 둥지가 죽어도 자폭형은 남음
    - 산성 분출 (AcidSprayer, 사거리 안 가장 가까운 플레이어)
    - HP 0 -> 둥지 분열체 알파 / 베타로 분리 (수송형의 사망 시 소환과 같은 방식)
    """

    KIND = P.MK_BOSS_NEST
    TARGET, RANGED = "base", False
    HALF = 1.5  # 본체 정사각형 반 변(타일) -> 3x3 타일 (임시값)
    RADIUS = 1.5  # 폭발 판정 / 밀어내기용 원 크기
    HEAVY = True
    STATS = Stats(atk=1, aspd=1, spd=1, rng=1)  # 임시값
    IMMUNE = frozenset({"taunt", "knockback", "stun"})  # 도발 / 넉백 / 기절 무시 (감속만 받음)
    DEF_RATIO, HITS, BOSS, GIVES_GOLD = 0.2, 100, True, False  # 솔로 기준 기본 공격 100대
    # ---- 특수 수치 (임시값) ----
    SPIRAL_START = 11  # 나선 시작 반경(타일, 거점 중심 기준)
    SPIRAL_SHRINK = 0.0625  # 반경 감소 속도(초당 타일)
    STAGGER_TIME = 0.5  # 구조물 파괴 후 경직(초)
    SUMMON_TYPE = Suicide
    SUMMON_COUNT = 3  # 1회 소환 수
    SUMMON_INTERVAL = 12.0  # 소환 주기(초)
    SUMMON_CAP = 12  # 소환한 자폭형 상한선
    SPLIT_HP_RATIO = 0.4  # 분열체 체력 = 둥지 체력의 40% (NestSplit.HITS로 계산)
    SPLIT_GAP = 1.2  # 분열체가 좌우로 떨어져 생기는 거리(타일)

    def __init__(self, field, mid, pos):
        center = field.base.center
        super().__init__(field, mid, center + Vec(self.SPIRAL_START, 0))  # 시작 반경 위에서 등장
        self.spiral_r = self.SPIRAL_START
        self.turn = 1  # 1 = 시계 방향 (y축이 아래라 각도 증가 = 시계 방향)
        self.stagger_t = 0.0
        self.summon_t = 0.0
        self.summons = []
        self.solo = _is_solo(field)
        self.init_acid(self.ACID_CD)

    # ---------- 갱신 ----------
    def tick(self, dt):
        """소환 / 산성 분출은 경직 중에도 동작"""
        self.update_acid(dt)
        self.summon_t += dt
        if self.summon_t >= self.SUMMON_INTERVAL:
            self.summon_t = 0.0
            self.summon()

    def summon(self):
        self.summons = [m for m in self.summons if not m.remove]
        if len(self.summons) > self.SUMMON_CAP - self.SUMMON_COUNT:
            return  # 3마리 분량 자리가 없으면 소환 중단
        r = self.SUMMON_TYPE.RADIUS
        for _ in range(self.SUMMON_COUNT):
            p = self.pos + Vec(1, 0).rotate(random.uniform(0, 360)) * (self.HALF + r + 0.2)
            self.field.clamp_to_map(p, r)
            m = self.field.spawn(self.SUMMON_TYPE, p)
            m.gives_gold = False  # 보스가 소환한 몬스터는 골드 없음
            self.summons.append(m)

    def act(self, dt):
        if self.stagger_t > 0:
            self.stagger_t -= dt
            return
        center = self.field.base.center
        self.spiral_r = max(0.0, self.spiral_r - self.SPIRAL_SHRINK * dt)
        rel = self.pos - center
        if rel.length_squared() < 1e-12:
            rel = Vec(1, 0)
        step = self.speed() * dt
        nxt = self.pos
        for _ in range(2):
            ang = math.degrees(step / max(self.spiral_r, 0.5)) * self.turn
            nxt = center + rel.normalize().rotate(ang) * self.spiral_r
            if _box_inside(self.body_box(nxt), self.field.map_box):
                break
            self.turn = -self.turn  # 맵 경계에 닿으면 회전 방향 반전 (안전장치)
        d = nxt - self.pos
        dist = d.length()
        if dist > 1e-9:  # 궤도에서 벗어나 있으면 궤도로 돌아옴
            self.pos = self.pos + d / dist * min(dist, step * 1.5 + self.SPIRAL_SHRINK * dt)
        box = self.body_box()
        # 구조물은 닿자마자 즉시 파괴 + 짧은 경직
        hit = [s for s in self.field.structures.values() if s.box.overlaps(box)]
        for s in hit:
            self.field.destroy_structure(s)
        if hit:
            self.stagger_t = self.STAGGER_TIME
        # 본체가 거점에 닿으면 거점 체력 전부 소실 -> 패배
        if box.inflate(0.05).overlaps(self.field.base):
            self.field.base_destroyed_by(self)

    def on_death(self):
        """둥지 분열체 알파 / 베타로 분리 (좌우로 나뉘어 생성)"""
        team = NestTeam(self.solo)
        for i, (name, side) in enumerate((("알파", -1), ("베타", 1))):
            maker = functools.partial(NestSplit, name=name, team=team, index=i)
            self.field.queue_spawn(maker, self.pos + Vec(side * self.SPLIT_GAP, 0))

    # ---------- state 메시지 ----------
    def flags(self):
        return super().flags() | (P.MF_STAGGER if self.stagger_t > 0 else 0) | self.acid_flags()

    def aim(self):
        return self.acid_dir.angle() if self.acid_t is not None else None

    def boss_info(self):
        return {"id": self.id, "kind": self.KIND, "max_hp": round(self.max_hp, 2)}


class NestTeam:
    """
    둥지 분열체 알파 / 베타가 함께 쓰는 정보
    - 그룹 배정 (분열 순간 1회): 각 플레이어는 더 가까운 분열체 그룹에 배정.
      인원 차이가 2명 이상이면 두 분열체와의 거리 차이가 가장 작은 플레이어부터 적은 쪽으로 옮김
    - 솔로 모드: 그룹 배정 없이 둘 다 한 명을 추격
    """

    def __init__(self, solo):
        self.solo = solo
        self.members = []
        self.groups = None  # 분열체 -> 플레이어 id 집합

    def assign(self, field):
        a, b = self.members[0], self.members[1]
        groups = {a: [], b: []}
        for p in field.alive_players():
            pp = (p.x, p.y)
            groups[a if a.pos.distance_to(pp) <= b.pos.distance_to(pp) else b].append(p)
        while abs(len(groups[a]) - len(groups[b])) >= 2:
            big, small = (a, b) if len(groups[a]) > len(groups[b]) else (b, a)
            mover = min(groups[big], key=lambda p: abs(a.pos.distance_to((p.x, p.y))
                                                       - b.pos.distance_to((p.x, p.y))))  # fmt: skip
            groups[big].remove(mover)
            groups[small].append(mover)
        self.groups = {m: {p.id for p in ps} for m, ps in groups.items()}

    def candidates(self, split, field):
        """split이 노릴 수 있는 플레이어 목록"""
        alive = field.alive_players()
        if self.solo or self.groups is None:
            return alive
        if any(m.exploded for m in self.members if m is not split):
            return alive  # 다른 분열체가 자폭을 마치면 모든 플레이어가 자기 그룹
        mine = [p for p in alive if p.id in self.groups.get(split, ())]
        return mine or alive  # 그룹이 비면 다른 그룹의 플레이어


class NestSplit(AcidSprayer, SquareBody, Monster):
    """
    둥지 분열체 (알파 / 베타)
    - 초계하지 않고 플레이어 추격. 자폭형 소환 없음, 산성 분출 쿨타임 5초 (솔로 6초)
    - 대상 선택 (추격과 산성 분출 대상은 같음): 1순위 도발(추후 구현),
      2순위 자기 그룹에서 HP 비율이 가장 낮은 플레이어, 3순위 HP 비율이 같으면 가장 가까운 플레이어
      산성 분출 직후 또는 마지막으로 고른 뒤 3초가 지났을 때만 다시 고름 (예고 중에는 바꾸지 않음)
    - 처치되면 자폭 범위를 표시하며 2초 퓨즈 동안 절반 속도로 추격 후 자폭
      (플레이어 피해 10 × H/100, 몬스터 피해 1.2 × A, 반경 2.5)
      퓨즈 중에는 무적 + 도발 무시. 폭발은 플레이어와 몬스터 모두에게 적용
    - 솔로 모드: 알파 / 베타 산성 분출 쿨타임을 2.5초 어긋나게 시작, 한쪽이 예고 중이면 다른 쪽은 시작하지 않음
    """

    KIND = P.MK_NEST_SPLIT
    TARGET, RANGED = "player", False
    HALF = 1.0  # 2x2 타일 (임시값)
    RADIUS = 1.0
    HEAVY = True
    STATS = Stats(atk=1, aspd=1, spd=2, rng=1)
    DEF_RATIO, BOSS, GIVES_GOLD = 0.2, True, False
    HITS = ToxicNest.HITS * ToxicNest.SPLIT_HP_RATIO  # 둥지의 40% = 기본 공격 40대
    # ---- 특수 수치 (임시값) ----
    ACID_CD = 5.0
    SOLO_ACID_CD = 6.0
    SOLO_ACID_OFFSET = 2.5  # 솔로: 알파 / 베타 쿨타임 어긋남(초)
    RETARGET_TIME = 3.0  # 대상 재선택 간격(초)
    FUSE_TIME = Suicide.FUSE_TIME
    FUSE_SPEED_MUL = Suicide.FUSE_SPEED_MUL
    BLAST_ATK = 10
    BLAST_RADIUS = 2.5  # 자폭 반경(타일)

    def __init__(self, field, mid, pos, name="분열체", team=None, index=0):
        super().__init__(field, mid, pos)
        self.name = name
        self.team = team if team is not None else NestTeam(_is_solo(field))
        self.team.members.append(self)
        self.solo = self.team.solo
        offset = self.SOLO_ACID_OFFSET * index if self.solo else 0.0
        self.init_acid(self.acid_cooldown() + offset)
        self.fuse_t = None
        self.exploded = False
        self.target = None
        self.retarget_t = 0.0

    def acid_cooldown(self):
        return self.SOLO_ACID_CD if self.solo else self.ACID_CD

    def acid_blocked(self):
        return self.solo and any(o is not self and o.acid_t is not None for o in self.team.members)

    def choose_acid_target(self):
        """추격 대상과 같은 플레이어에게만 산성 분출"""
        p = self.target
        return p if _valid_player(self.field, p) and self.in_acid_reach(p) else None

    def on_acid_fired(self):
        self.retarget_t = 0.0  # 산성 분출 직후 대상 재선택

    def can_be_taunted(self):
        return self.fuse_t is None and super().can_be_taunted()  # 퓨즈 중 도발 무시

    def take_damage(self, atk, src_pos=None):
        if self.fuse_t is not None:
            return  # 퓨즈 중 무적
        super().take_damage(atk, src_pos)

    def lose_hp(self, dmg):
        """처치되면 바로 사라지지 않고 자폭 퓨즈 시작 (사망 연출은 자폭할 때)"""
        if self.remove or self.fuse_t is not None:
            return
        self.hp -= dmg
        self.field.damage_event(P.DMG_MONSTER, self.pos, dmg)
        if self.hp <= 1e-9:
            self.hp = 0
            self.fuse_t = 0.0
            self.cancel_acid()  # 퓨즈가 시작되면 산성 분출 중단
            self.field.notice(self.pos, P.NOTICE_FUSE)

    def speed(self):
        s = super().speed()
        return s * self.FUSE_SPEED_MUL if self.fuse_t is not None else s

    def choose_target(self):
        # TODO: 1순위 도발을 건 탱커형 플레이어 (도발 구현 후)
        cands = self.team.candidates(self, self.field)
        if not cands:
            return None

        def key(p):
            mh = getattr(p, "max_hp", 0) or 0
            ratio = p.hp / mh if mh > 0 else 1.0
            return ratio, self.pos.distance_to((p.x, p.y))

        return min(cands, key=key)

    def tick(self, dt):
        team = self.team
        if team.groups is None and not team.solo and len(team.members) >= 2:
            team.assign(self.field)  # 분열 순간 1회 (알파 / 베타가 모두 생긴 첫 틱)
        if not _valid_player(self.field, self.target):
            self.target = None
        if self.fuse_t is not None:
            # 퓨즈 중에는 마지막 대상을 계속 추격 (대상이 없어지면 가장 가까운 플레이어)
            if self.target is None:
                self.target = self.field.nearest_player(self.pos)
            self.fuse_t += dt
            if self.fuse_t >= self.FUSE_TIME:
                self.explode()
                self.remove = True
            return
        self.retarget_t -= dt
        if self.acid_t is None and (self.target is None or self.retarget_t <= 0):
            self.target = self.choose_target()
            self.retarget_t = self.RETARGET_TIME
        self.update_acid(dt)

    def act(self, dt):
        p = self.target if self.target is not None else self.field.nearest_player(self.pos)
        if p is None:
            return
        pp = Vec(p.x, p.y)
        stop = self.HALF + p.radius
        if self.pos.distance_to(pp) > stop:
            self.move_toward(pp, dt, stop)

    def explode(self):
        if self.exploded:
            return
        self.exploded = True
        self.field.queue_explosion(self.pos, self.BLAST_RADIUS, self.BLAST_ATK, self, False, "split")
        self.field.on_monster_killed(self)  # 사망 연출
        if all(m.exploded for m in self.team.members):
            self.field.notice(self.pos, P.NOTICE_BOSS_CLEAR)  # 독성 둥지 클리어

    # ---------- state 메시지 ----------
    def flags(self):
        f = super().flags() | self.acid_flags()
        return f | P.MF_FUSE if self.fuse_t is not None else f

    def aim(self):
        return self.acid_dir.angle() if self.acid_t is not None else None

    def cones(self):
        return [] if self.fuse_t is not None else super().cones()

    def boss_info(self):
        return {"id": self.id, "kind": self.KIND, "max_hp": round(self.max_hp, 2), "name": self.name}


# ---------------- 보스 3: 철갑 파쇄자 ----------------
class IronCrusher(SquareBody, Monster):
    """
    장갑형 + 돌파형 강화 버전 보스 (철갑 파쇄자)
    - 방향별 장갑: 바라보는 방향 기준 정면 90도 / 후면 90도 / 나머지 측면. 기절 중에는 전 방향 def 0
      정면 def는 남은 장갑판 수에 따라 0.7A -> 0.6A -> 0.4A -> 0, 측면 0.3A, 장갑판이 모두 깨지면 측면도 0
    - 저지 불가(부분): 감속 / 넉백 / 기절 무시, 도발은 받음 (돌진 충돌로 인한 자기 기절은 예외)
    - 거점으로 진격하다 반경 8타일 안에 플레이어가 오면 추격, 10타일 밖으로 벗어나면 놓침
      대상 선택: 1순위 도발(추후 구현), 2순위 가장 가까운 플레이어
      돌진이 끝난 직후 또는 마지막으로 고른 뒤 3초가 지났을 때만 다시 고름 (예고 중에는 바꾸지 않음)
      돌진 쿨타임 중에는 추격하며 근접 공격
    - 돌진: 대상이 6rng(가장자리 기준) 안이면 정지 후 예고(1.5초, 마지막 0.5초 조준 고정) -> 8spd로 최대 12타일
        플레이어 충돌: 피해 8 + 넉백 5타일, 그 자리에서 멈춤
        구조물 충돌: 구조물 즉시 파괴 + 3초 기절 + 장갑판 1장 파괴
        거점 충돌: 거점 피해 20 + 3초 기절 (장갑판은 안 깨짐)
        맵 경계 충돌: 1.5초 기절 (장갑판은 안 깨짐)
      반경 8타일 안에 플레이어가 없고 거점이 6rng(가장자리끼리) 안이면 거점으로 돌진
    - 장갑판(BossPart): 정면 누적 피해(def 적용 전) 10 × A마다 1장 파괴 (솔로 7 × A, × 인원 수)
    - 광폭화(장갑판 0장): 전 방향 def 0, 돌진 쿨 3초, 예고 1초, spd 2, 구조물 충돌 기절 2초
    - 솔로 모드: 예고 2초(광폭화 1.5초), 장갑판 파괴 누적 피해 7 × A
    - HP = 80 × A × 인원 수 (후면 def 0 기준 기본 공격 80대)
    """

    KIND = P.MK_BOSS_IRON
    TARGET, RANGED = "player", False
    HALF = 1.0  # 2x2 타일 (임시값)
    RADIUS = 1.0
    HEAVY = True
    STATS = Stats(atk=3, aspd=1, spd=1.5, rng=1)  # 임시값
    IMMUNE = frozenset({"slow", "knockback", "stun"})  # 저지 불가(부분) - 도발은 받음
    # self.defense는 정면 장갑판 3장 기준이고 실제 방어력은 방향별로 계산 (zone_defense)
    DEF_RATIO, HITS, BOSS, GIVES_GOLD = 0.7, 80, True, False  # HITS = 후면(def 0) 기준 타수
    # ---- 특수 수치 (임시값, 방어력은 A에 대한 비율) ----
    FRONT_DEF_RATIO = {3: 0.7, 2: 0.6, 1: 0.4, 0: 0.0}  # 남은 장갑판 수 -> 정면 def / A
    SIDE_DEF_RATIO = 0.3
    REAR_DEF_RATIO = 0.0
    FRONT_HALF_ARC = 45  # 정면: 바라보는 방향 기준 좌우 45도
    REAR_HALF_ARC = 45  # 후면: 등 뒤 기준 좌우 45도
    DETECT_RANGE = 8  # 플레이어 감지 반경(타일)
    LOSE_RANGE = 10  # 대상을 놓치는 반경(타일)
    RETARGET_TIME = 3.0  # 대상 재선택 간격(초)
    CHARGE_START = 6  # 돌진 시작 거리(rng, 가장자리 기준)
    CHARGE_SPD = 8  # 돌진 속도(spd) = 초당 4타일
    CHARGE_DIST = 12  # 돌진 최대 거리(타일)
    CHARGE_ATK = 8  # 돌진 피해
    KNOCKBACK = 5  # 돌진에 맞은 플레이어 넉백(타일)
    CHARGE_CD = 6.0  # 돌진이 끝나고 쿨타임(초)
    WARN_TIME = 1.5  # 돌진 예고(초)
    LOCK_TIME = 0.5  # 예고 중 마지막 조준 고정(초)
    STRUCT_STUN = 3.0  # 구조물 충돌 기절(초)
    BASE_STUN = 3.0  # 거점 충돌 기절(초)
    EDGE_STUN = 1.5  # 맵 경계 충돌 기절(초)
    BASE_ATK = 20  # 거점 충돌 피해
    ARMOR_PLATES = 3
    ARMOR_BREAK_HITS = 10  # 정면 누적 피해(def 적용 전) 10 × A면 장갑판 1장 파괴 (기본 공격 10대)
    # 광폭화
    RAGE_CD = 3.0
    RAGE_WARN = 1.0
    RAGE_SPD = 2
    RAGE_STRUCT_STUN = 2.0
    # 솔로 모드
    SOLO_WARN = 2.0
    SOLO_RAGE_WARN = 1.5
    SOLO_ARMOR_BREAK_HITS = 7

    def __init__(self, field, mid, pos):
        super().__init__(field, mid, pos)
        self.solo = _is_solo(field)
        hits = self.SOLO_ARMOR_BREAK_HITS if self.solo else self.ARMOR_BREAK_HITS
        brk = hits * self.wave_a * self.hp_mul()  # 인원이 많으면 HP처럼 같이 늘림
        # 장갑판: 내구도 = 장갑판이 깨지는 정면 누적 피해. 깨지면 복구되지 않음(무력화 시간 무한)
        self.plates = [BossPart(f"장갑판{i + 1}", (0, 0), (0, 0), 0, brk) for i in range(self.ARMOR_PLATES)]
        to_base = field.base.center - self.pos
        self.facing = to_base.normalize() if to_base.length_squared() else Vec(-1, 0)  # 바라보는 방향
        self.target = None  # 추격 중인 플레이어 (None = 거점으로 진격)
        self.retarget_t = 0.0
        self.state = "move"  # move | warn | charge
        self.warn_t = 0.0
        self.aim_base = False  # True = 거점 돌진 예고
        self.charging = False  # battlefield.separate()에서 돌진 중에는 밀어내기 제외
        self.charge_dir = Vec(self.facing)
        self.charge_travel = 0.0
        self.charge_cd_t = 0.0

    def base_hp(self):
        """후면(def 0) 기준: HP = HITS × A"""
        return self.HITS * self.wave_a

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
        return spd_tiles(self.RAGE_SPD if self.enraged() else self.spd)  # 감속 무시

    # ---------- 방향별 장갑 ----------
    def zone_defense(self, src_pos):
        """피해가 날아온 위치 -> (방향, def)"""
        if self.stun_t > 0:
            return "weak", 0  # 기절 중에는 전 방향 def 0
        a_ = self.wave_a
        side = 0 if self.enraged() else self.SIDE_DEF_RATIO * a_
        v = (Vec(src_pos) - self.pos) if src_pos is not None else Vec()
        if not v.length_squared():
            return "side", side
        a = abs(self.facing.angle_to(v))
        if a <= self.FRONT_HALF_ARC:
            return "front", self.FRONT_DEF_RATIO[self.plates_left()] * a_
        if a >= 180 - self.REAR_HALF_ARC:
            return "rear", self.REAR_DEF_RATIO * a_
        return "side", side

    def take_damage(self, atk, src_pos=None):
        if self.remove:
            return
        zone, d = self.zone_defense(src_pos)
        if zone == "front":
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
        self.field.notice(self.pos, P.NOTICE_PLATE_BROKEN)
        if self.enraged():
            self.field.notice(self.pos + Vec(0, -0.5), P.NOTICE_RAGE)
            self.charge_cd_t = min(self.charge_cd_t, self.RAGE_CD)

    # ---------- 대상 ----------
    def player_gap(self, p):
        """본체 가장자리 ~ 플레이어 가장자리 거리"""
        pp = Vec(p.x, p.y)
        return max(0.0, self.body_box().nearest_point(pp).distance_to(pp) - p.radius)

    def update_target(self, dt):
        if not _valid_player(self.field, self.target):
            self.target = None
        if self.target is not None and self.pos.distance_to((self.target.x, self.target.y)) > self.LOSE_RANGE:
            self.target = None  # 10타일 밖으로 벗어나면 놓침
        self.retarget_t -= dt
        if self.target is not None and self.retarget_t > 0:
            return
        # TODO: 1순위 도발을 건 탱커형 플레이어 (도발 구현 후)
        near = self.field.nearest_player(self.pos)
        if near is not None and self.pos.distance_to((near.x, near.y)) <= self.DETECT_RANGE:
            if self.target is None:
                self.field.notice(self.pos, P.NOTICE_SPOTTED)
            self.target = near
            self.retarget_t = self.RETARGET_TIME
        # 8타일 안에 아무도 없으면 지금 대상(10타일 안)을 유지

    # ---------- 갱신 ----------
    def tick(self, dt):
        if not self.charging:
            self.charge_cd_t = max(0.0, self.charge_cd_t - dt)

    def act(self, dt):
        if self.charging:
            self.charge_step(dt)
            return
        if self.state == "warn":
            self.update_warn(dt)
            return
        self.update_target(dt)
        ready = self.charge_cd_t <= 0
        if self.target is not None:
            if ready and self.player_gap(self.target) <= self.CHARGE_START:
                self.start_warn(False)
            else:
                self.chase(dt)
        elif ready and _box_gap(self.body_box(), self.field.base) <= self.CHARGE_START:
            self.start_warn(True)
        else:
            self.advance(dt)

    def face(self, v):
        if v.length_squared():
            self.facing = v.normalize()

    def chase(self, dt):
        """돌진 쿨타임 중: 추격하며 근접 공격"""
        p = self.target
        pp = Vec(p.x, p.y)
        if self.player_gap(p) > self.rng:
            self.face(pp - self.pos)
            self.move_toward(pp, dt, self.HALF + p.radius)
        elif self.attack_timer >= 1 / self.aspd:
            self.attack_timer = 0.0
            self.face(pp - self.pos)
            self.field.hit_player(p, self.atk)

    def advance(self, dt):
        """거점으로 진격 (거점 앞에서는 돌진 쿨타임이 돌 때까지 대기)"""
        target = self.field.base.nearest_point(self.pos)
        self.face(target - self.pos)
        self.move_toward(target, dt, self.HALF + 0.1)

    # ---------- 돌진 ----------
    def aim_point(self):
        if self.aim_base:
            return self.field.base.nearest_point(self.pos)
        if _valid_player(self.field, self.target):
            return Vec(self.target.x, self.target.y)
        return None  # 예고 중 대상이 없어지면 지금 방향 유지

    def start_warn(self, at_base):
        self.state, self.warn_t, self.aim_base = "warn", 0.0, at_base
        p = self.aim_point()
        if p is not None:
            self.face(p - self.pos)

    def warn_locked(self):
        return self.state == "warn" and self.warn_t >= self.warn_time() - self.LOCK_TIME

    def update_warn(self, dt):
        """예고 중에는 정지. 대상을 계속 조준하다가 마지막 0.5초는 방향 고정"""
        self.warn_t += dt
        if not self.warn_locked():
            p = self.aim_point()
            if p is not None:
                self.face(p - self.pos)
        if self.warn_t >= self.warn_time():
            self.state, self.charging = "charge", True
            self.charge_dir = Vec(self.facing)
            self.charge_travel = 0.0

    def end_charge(self, stun=0.0):
        self.charging, self.state = False, "move"
        self.charge_cd_t = self.charge_cooldown()
        self.retarget_t = 0.0  # 돌진이 끝난 직후 대상 재선택
        if stun > 0:
            self.stun_t = stun  # 자기 기절 (저지 불가 예외라 apply_stun을 거치지 않음)
            self.field.notice(self.pos, P.NOTICE_CRASH)

    def charge_step(self, dt):
        field = self.field
        step = min(spd_tiles(self.CHARGE_SPD) * dt, self.CHARGE_DIST - self.charge_travel)
        new_pos = self.pos + self.charge_dir * step
        box = self.body_box(new_pos)
        # 1) 맵 경계: 기절 1.5초, 장갑판은 안 깨짐
        if not _box_inside(box, field.map_box):
            self.end_charge(self.EDGE_STUN)
            return
        # 2) 구조물: 즉시 파괴 + 장갑판 1장 파괴 + 기절
        hit = [s for s in field.structures.values() if s.box.overlaps(box)]
        if hit:
            for s in hit:
                field.destroy_structure(s)
            self.break_plate()
            self.end_charge(self.RAGE_STRUCT_STUN if self.enraged() else self.STRUCT_STUN)
            return
        # 3) 거점: 피해 + 기절, 장갑판은 안 깨짐
        if box.overlaps(field.base):
            field.hit_base(self.BASE_ATK, field.base.nearest_point(new_pos))
            self.end_charge(self.BASE_STUN)
            return
        self.pos = new_pos
        self.charge_travel += step
        # 4) 플레이어: 피해 + 넉백, 그 자리에서 멈춤 (좀비는 통과)
        for p in field.alive_players():
            if box.circle_hits((p.x, p.y), p.radius):
                field.hit_player(p, self.CHARGE_ATK)
                field.knockback_player(p, self.charge_dir, self.KNOCKBACK)
                self.end_charge()
                return
        if self.charge_travel >= self.CHARGE_DIST - 1e-6:
            self.end_charge()  # 최대 거리 지점에서 멈춤

    # ---------- state 메시지 ----------
    def flags(self):
        f = super().flags()
        if self.charging:
            f |= P.MF_CHARGE
        if self.state == "warn":
            f |= P.MF_WARN | (P.MF_LOCK if self.warn_locked() else 0)
        if self.enraged():
            f |= P.MF_RAGE
        return f

    def aim(self):
        return self.facing.angle()  # 항상 바라보는 방향 (장갑판 위치 표시용)

    def lanes(self):
        """돌진 예고 경로: 폭 = 본체 폭, 길이 = 최대 돌진 거리"""
        if self.state != "warn":
            return []
        end = self.pos + self.facing * self.CHARGE_DIST
        style = P.LANE_LOCK if self.warn_locked() else P.LANE_WARN
        return [_lane_row(self.id, self.pos, end, self.HALF * 2, style)]

    def boss_info(self):
        return {"id": self.id, "kind": self.KIND, "max_hp": round(self.max_hp, 2),
                "plates": self.plates_left(), "plates_max": self.ARMOR_PLATES}  # fmt: skip


# 종류 코드 -> 클래스 (battlefield.spawn("armored", ...) 처럼 쓸 수 있게)
MONSTER_CLASSES = {
    cls.KIND: cls
    for cls in (MeleeBaseBasic, Armored, Transport, RangedBaseBasic, Artillery, Sniper,
                MeleePlayerBasic, Suicide, Breaker, RangedPlayerBasic, MachineGun, PuddleThrower,
                TransportBoss, ToxicNest, NestSplit, IronCrusher)  # fmt: skip
}


def build_flow_field(grid, goal):
    """거점(goal)까지의 길찾기 표를 만든다.

    grid: 2차원 리스트 (True = 지나갈 수 없음)
    goal: (x, y) 칸 좌표
    반환: 칸마다 goal까지의 거리 (BFS)
    """
    # TODO: BFS로 구현 (건물이 놓이거나 부서질 때만 다시 계산)
    #       지금 몬스터는 목표를 향해 직선으로 이동하고, 구조물에 막히면 공격한다.
    raise NotImplementedError
