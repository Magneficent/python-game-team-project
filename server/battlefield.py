"""전투 필드 (서버 전용). 거점·구조물·몬스터·투사체·장판과 피해 처리를 담당한다.

- game.Game이 self.field = Battlefield(self.players)로 들고, 매 틱 update(dt)를 부른다.
- 한 번만 일어나는 연출(피해 숫자, 폭발 등)은 self.events에 쌓고,
  Game이 take_events()로 꺼내 event 메시지로 보낸다.
- state 메시지에 들어갈 칸은 state_fields()가 만든다.
- 형식: MOSTER_TEST/몬스터_통신_형식_초안.pdf (검토 전 초안)
- 모든 좌표·거리는 타일 단위.

[완성본에서 바뀐 점]
몬스터 파트가 테스트용으로 넣었던 임시 구현([임시-거점/플레이어/구조물/맵])을 실제 게임 규칙으로 바꿨다.
- 값은 server/dummy_data.py 대신 common/config.py에서 가져온다 (맵 40×26, 거점은 맵 가운데).
- 플레이어 피해는 Player.apply_damage()로 넘겨 방어막·피해 감소·사망을 game.py 규칙대로 처리한다.
- 플레이어 탄환: 속도·관통 판정(작은 걸음으로 나눠 이동), 정찰가 거리 비례 피해.
- 수류탄(공격가), 지뢰(건축가), 처치 보상 콜백(on_kill), 라운드별 몬스터 수치 보정(spawn).
- 함수 이름·인자는 그대로 두었으므로 몬스터 코드(server/monsters.py)는 바꾸지 않아도 된다.
"""

from common import config as C
from common import protocol as P
from server.geom import Box, Vec, clamp
from server.monsters import KNOCKBACK_TIME, MONSTER_CLASSES, calc_damage

# ---------------------------------------------------------------
# 맵·거점·구조물·플레이어 값 (common/config.py)
# ---------------------------------------------------------------
MAP_W, MAP_H = C.MAP_W, C.MAP_H  # 맵 크기(타일)
BASE_HP, BASE_DEF = C.BASE_MAX_HP, C.BASE_DEF
STRUCT_HP, STRUCT_DEF = C.STRUCT_HP, C.STRUCT_DEF
PLAYER_RADIUS = C.PLAYER_RADIUS  # 플레이어 몸 반지름(타일)

BULLET_SPEED = C.MONSTER_BULLET_SPEED  # 몬스터 직선 탄환 속도(초당 타일)
BULLET_RADIUS = 0.1  # 탄환 반지름(타일)
LOB_FLIGHT_TIME = 1.0  # 포물선 공격 비행 시간(초)
BULLET_SUBSTEP = 0.25  # [완성본 추가] 탄환을 이 길이(타일)씩 나눠 움직이며 판정 (빠른 탄이 몬스터를 뚫고 지나가지 않게)


class Structure:
    """플레이어가 지은 방어 시설 1칸. 몬스터는 cell / box / hp / id만 씀
    [4주차] kind = 'wall'(벽) | 'fence'(울타리) | 'turret'(포탑). 모두 몬스터 길을 막음"""

    def __init__(self, sid, cell, owner=None, kind="wall"):
        self.id = sid
        self.cell = cell
        self.box = Box(cell[0], cell[1], 1, 1)
        self.kind = kind  # [4주차] 건축물 종류
        self.max_hp = C.BUILDS[kind]["hp"]  # [4주차] 종류마다 체력이 달라 최대 체력을 따로 기억 (수리용)
        self.hp = self.max_hp
        self.owner = owner  # [완성본 추가] 지은 플레이어 id
        self.fire_cd = 0.0  # [4주차] 포탑 사격 쿨타임

    def state_row(self):
        # [4주차] 끝에 kind, max_hp를 붙여 클라이언트가 종류별로 그림: [id, cx, cy, hp, kind, max_hp]
        return [self.id, self.cell[0], self.cell[1], round(max(self.hp, 0), 2), self.kind, self.max_hp]


class Mine:
    """[완성본 추가] 건축가 지뢰: 몬스터가 trigger 안에 들어오면 터짐 (플레이어는 피해 없음)"""

    def __init__(self, mid, pos, owner, atk):
        self.id = mid
        self.pos = Vec(pos)
        self.owner = owner
        self.atk = atk

    def state_row(self):
        return [self.id, round(self.pos.x, 2), round(self.pos.y, 2)]


class Bullet:
    """직선 탄환. hits = 'player' | 'base' | 'monster' | 'structure'"""

    def __init__(self, bid, pos, direction, max_dist, atk, hits, src, speed=None):
        self.id = bid
        self.pos = Vec(pos)
        self.vel = direction.normalize() * (speed or BULLET_SPEED)
        self.max_dist = max_dist
        self.travelled = 0.0
        self.atk = atk
        self.base_atk = atk  # [완성본 추가] 거리 보너스 계산 전 피해
        self.far_bonus = 0.0  # [완성본 추가] 정찰가: 먼 거리 1타일당 피해 증가율
        self.hits = hits
        self.src = src  # 쏜 주체: 플레이어면 "p", 몬스터면 kind 코드
        self.radius = BULLET_RADIUS
        self.dead = False
        self.owner = None  # [4주차] 쏜 플레이어 (증강 효과용, 포탑·몬스터 탄은 None)
        self.pierce = 0  # [4주차] 더 뚫고 지나갈 수 있는 몬스터 수 (차지샷)
        self.hit_ids = set()  # [4주차] 관통 중 이미 맞힌 몬스터 id (같은 몬스터를 두 번 맞히지 않게)

    def state_row(self):
        return [self.id, self.src, round(self.pos.x, 2), round(self.pos.y, 2)]


class Lob:
    """포물선 공격. kind = LOB_BLAST(포격형) | LOB_PUDDLE(장판형) | LOB_SPORE(보스 포자탄)"""

    def __init__(self, lid, start, target, atk, radius, kind, owner, flight=LOB_FLIGHT_TIME):
        self.id = lid
        self.flight = flight  # [완성본 추가] 비행 시간 (수류탄은 더 빠름)
        self.start = Vec(start)
        self.target = Vec(target)
        self.atk = atk
        self.radius = radius
        self.kind = kind
        self.owner = owner  # 쏜 몬스터 (장판 수치 / 포자 소환용)
        self.t = 0.0

    @property
    def landed(self):
        return self.t >= self.flight

    def state_row(self):
        return [self.id, self.kind, round(self.start.x, 2), round(self.start.y, 2),
                round(self.target.x, 2), round(self.target.y, 2),
                round(min(self.t / self.flight, 1.0), 2)]  # fmt: skip


class Puddle:
    """장판. 겹쳐 깔릴 수 있지만 피해는 중첩되지 않음 (몬스터는 피해 없음)"""

    def __init__(self, pid, pos, r, atk, duration, tick):
        self.id = pid
        self.pos = Vec(pos)
        self.r = r
        self.atk = atk
        self.t_left = duration
        self.tick = tick

    def state_row(self):
        return [self.id, round(self.pos.x, 2), round(self.pos.y, 2), self.r, round(self.t_left, 2)]


class Battlefield:
    def __init__(self, players):
        self.players = players  # Game.players (pid -> Player), 같은 dict를 공유
        self.map_box = Box(0, 0, MAP_W, MAP_H)
        # 거점 위치·크기·체력 (몬스터는 base(Box), base_hp만 씀)
        self.base = Box(C.BASE_X, C.BASE_Y, C.BASE_W, C.BASE_H)
        self.base_hp = BASE_HP
        self.base_max_hp = BASE_HP
        self.game_over_reason = None  # 거점이 파괴되면 P.GO_xxx

        self.structures = {}  # (cx, cy) -> Structure
        self.monsters = []
        self.bullets = []
        self.lobs = []
        self.puddles = []
        self.events = []  # 보낼 event 메시지
        self.pending_spawns = []  # (클래스, 위치)
        self.pending_explosions = []  # (위치, 반경, atk, 원인 몬스터, 구조물 피해 여부, src)
        self._next_id = 1
        # [완성본 추가]
        self.mines = []  # 건축가 지뢰
        self.grenades = []  # 공격가 수류탄 (Lob과 같은 모양으로 state.lobs에 들어감)
        self.round = 1  # 라운드별 몬스터 수치 보정에 사용
        self.on_kill = None  # 몬스터가 죽으면 부를 함수 (Game이 보상 처리용으로 연결)
        # [4주차] 증강 효과를 Game에 맡기는 콜백 (battlefield는 증강 규칙을 모름)
        self.on_player_hurt = None  # (player, 받은 피해) 플레이어가 맞았을 때
        self.on_bullet_hit = None  # (bullet, monster, 피해) 플레이어 탄이 몬스터를 맞혔을 때
        self.on_structure_lost = None  # (structure) 건축물이 부서졌을 때
        self.marks = {}  # [4주차] 집중 공격 표시: 몬스터 id -> [표시한 플레이어 id, 남은 시간, 배율]
        self.base_invuln_t = 0.0  # [4주차] 거점 무적 남은 시간 (거점 보호막 증강)

    def new_id(self):
        i = self._next_id
        self._next_id += 1
        return i

    # ------------------------------------------------------------
    # 플레이어
    # ------------------------------------------------------------
    def alive_players(self):
        return [p for p in self.players.values() if p.hp > 0 and p.in_world]

    def nearest_player(self, pos):
        best, best_d = None, float("inf")
        for p in self.alive_players():
            if getattr(p, "buffs", {}).get("stealth", 0) > 0:
                continue  # [4주차] 정찰가 은신 중이면 몬스터의 목표에서 빠짐
            d = pos.distance_to((p.x, p.y))
            if d < best_d:
                best, best_d = p, d
        return best

    def hit_player(self, player, atk):
        """몬스터가 플레이어에게 피해. 방어막·피해 감소·사망은 Player.apply_damage가 처리"""
        if player is None or player.hp <= 0:
            return
        dmg = player.apply_damage(calc_damage(atk, player.defense))
        if dmg > 0:
            self.damage_event(P.DMG_PLAYER, (player.x, player.y), dmg)
            if self.on_player_hurt is not None:  # [4주차] 가시 갑옷·불굴·은신 같은 '맞으면 발동' 증강
                self.on_player_hurt(player, dmg)

    # 돌진 넉백 (플레이어 이동과 kb_vel / kb_t 약속 유지)
    def knockback_player(self, player, direction, dist_tiles):
        if direction.length_squared() == 0:
            return
        player.kb_vel = direction.normalize() * dist_tiles / KNOCKBACK_TIME
        player.kb_t = KNOCKBACK_TIME

    def add_player_bullet(self, player, aim, atk, max_dist, far_bonus=0.0, pierce=0, start=None):
        """플레이어 사격. aim = 방향 벡터. far_bonus = 정찰가 거리 비례 피해율
        [4주차] pierce = 관통 수(차지샷), start = 총알이 나가는 위치(아킴보는 옆으로 조금 띄움)"""
        b = self.add_bullet(start or (player.x, player.y), Vec(aim), max_dist, atk, "monster", "p",
                            speed=C.PLAYER_BULLET_SPEED)
        if b is not None:
            b.far_bonus = far_bonus
            b.owner = player  # [4주차] 증강 효과(둔화·흡혈·넉백 등)를 누구 것으로 적용할지
            b.pierce = pierce
        return b

    def blast_monsters(self, pos, radius, atk, src):
        """[4주차] 플레이어 편 폭발 (유탄·자폭 장치·거점 방출): 몬스터에게만 피해.
        몬스터 폭발(queue_explosion)은 플레이어도 다치므로 따로 만듦"""
        pos = Vec(pos)
        self.event(P.EV_EXPLOSION, x=round(pos.x, 2), y=round(pos.y, 2), r=radius, src=src)
        for m in list(self.monsters):
            if not m.remove and m.pos.distance_to(pos) <= radius + m.radius:
                m.take_damage(atk, pos)

    def add_grenade(self, start, target, atk, radius):
        """[완성본 추가] 공격가 수류탄: 날아가서 터지면 몬스터에게만 피해"""
        g = Lob(self.new_id(), start, target, atk, radius, P.LOB_GRENADE, None,
                flight=C.SKILLS["grenade"]["flight"])
        self.grenades.append(g)
        return g

    def add_mine(self, pos, owner, atk):
        """[완성본 추가] 건축가 지뢰 설치"""
        m = Mine(self.new_id(), pos, owner, atk)
        self.mines.append(m)
        return m

    # ------------------------------------------------------------
    # 소환 / 건축
    # ------------------------------------------------------------
    def spawn(self, kind, pos=None):
        """kind = protocol.MK_xxx 또는 몬스터 클래스. pos가 없으면 맵 오른쪽 끝"""
        cls = MONSTER_CLASSES[kind] if isinstance(kind, str) else kind
        if pos is None:
            margin = getattr(cls, "HALF", 1)
            pos = (MAP_W - margin, MAP_H / 2)
        m = cls(self, self.new_id(), pos)
        self.scale_monster(m)  # [완성본 추가] 라운드에 맞게 체력·공격력·속도 보정
        self.monsters.append(m)
        return m

    def scale_monster(self, m):
        """[완성본 추가] 기획서 수치(1 단위)를 게임 크기로 키움.
        소환·분열로 생기는 몬스터도 spawn()을 거치므로 모두 같은 규칙을 받는다."""
        r = self.round - 1
        boss = m.KIND in P.BOSS_KINDS
        if boss:
            hp_mul = C.BOSS_HP_MUL + C.BOSS_HP_MUL_PER_ROUND * r
            hp_mul *= C.BOSS_HP_PARTY.get(len(self.players), 1.0) * C.BOSS_KIND_HP.get(m.KIND, 1.0)
        else:
            hp_mul = C.MONSTER_HP_MUL + C.MONSTER_HP_MUL_PER_ROUND * r
            m.spd *= C.MONSTER_SPEED_MUL
        m.hp *= hp_mul
        m.max_hp = m.hp  # 클라이언트 체력바용
        atk_mul = (C.MONSTER_ATK_MUL + C.MONSTER_ATK_MUL_PER_ROUND * r) * C.KIND_ATK_MUL.get(m.KIND, 1)
        m.atk *= atk_mul
        # 보스·특수 공격 피해(클래스 상수)도 같은 배율로. 인스턴스 값이 클래스 값을 가린다
        for name in ("ARRIVAL_ATK", "CHARGE_ATK", "CANNON_ATK", "TURRET_ATK", "ACID_ATK",
                     "BLAST_ATK", "BASE_ATK"):
            if hasattr(m, name):
                setattr(m, name, getattr(m, name) * atk_mul)
        # 장갑판·포탑 내구도는 플레이어 무기 피해(10~40) 크기에 맞춤
        for name in ("ARMOR_BREAK_ATK", "SOLO_ARMOR_BREAK_ATK"):
            if hasattr(m, name):
                setattr(m, name, getattr(m, name) * C.BOSS_PART_MUL)
        for part in getattr(m, "turrets", ()):
            part.max_dur = part.dur = part.max_dur * C.BOSS_PART_MUL

    def queue_spawn(self, cls, pos):
        self.pending_spawns.append((cls, Vec(pos)))

    def add_structure(self, cell, owner=None, kind="wall"):
        """구조물 설치 (game.on_build가 검사를 마친 뒤 부름). 못 지으면 None
        [4주차] kind = 건축물 종류 (벽·울타리·포탑)"""
        s = Structure(self.new_id(), cell, owner, kind)
        if (cell in self.structures or s.box.overlaps(self.base)
                or not (0 <= cell[0] < MAP_W and 0 <= cell[1] < MAP_H)):  # fmt: skip
            return None
        self.structures[cell] = s
        return s

    def remove_structure(self, cell):
        self.structures.pop(cell, None)

    # ------------------------------------------------------------
    # 이벤트
    # ------------------------------------------------------------
    def event(self, ev_kind, **data):
        self.events.append({"type": P.EVENT, "kind": ev_kind, **data})

    def damage_event(self, target, pos, amount):
        self.event(P.EV_DAMAGE, target=target, x=round(pos[0], 2), y=round(pos[1], 2),
                   amount=round(amount, 2))  # fmt: skip

    def notice(self, pos, code):
        self.event(P.EV_NOTICE, x=round(pos[0], 2), y=round(pos[1], 2), code=code)

    def on_monster_killed(self, m):
        # 몬스터 종류는 mkind (event의 "kind"는 이벤트 종류라서 이름이 겹치지 않게)
        self.event(P.EV_MONSTER_DEATH, id=m.id, mkind=m.KIND, x=round(m.pos.x, 2), y=round(m.pos.y, 2))
        if self.on_kill is not None:  # [완성본 추가] 골드·경험치 지급은 Game이 처리
            self.on_kill(m)

    def take_events(self):
        out, self.events = self.events, []
        return out

    # ------------------------------------------------------------
    # 피해
    # ------------------------------------------------------------
    def hit_base(self, atk, pos):
        if self.base_hp <= 0:
            return
        if self.base_invuln_t > 0:
            return  # [4주차] 거점 보호막 증강: 무적 시간에는 피해 없음
        dmg = calc_damage(atk, BASE_DEF)
        self.base_hp -= dmg
        self.damage_event(P.DMG_BASE, pos, dmg)
        if self.base_hp <= 0 and self.game_over_reason is None:
            self.game_over_reason = P.GO_BASE_DESTROYED

    # 보스가 거점에 도달 -> 거점 체력 전부 소실 -> game.py가 패배 처리
    def base_destroyed_by(self, monster):
        """보스가 거점에 도달: 거점 남은 체력 전부 소실"""
        if self.base_hp > 0:
            self.damage_event(P.DMG_BASE, self.base.center, self.base_hp)
            self.base_hp = 0
            self.game_over_reason = P.GO_BOSS_REACHED_BASE

    # 몬스터가 구조물에 피해
    def hit_structure(self, s, atk):
        if s.hp <= 0:
            return
        dmg = calc_damage(atk, STRUCT_DEF)
        s.hp -= dmg
        self.damage_event(P.DMG_STRUCTURE, s.box.center, dmg)
        if s.hp <= 1e-9:
            if self.structures.pop(s.cell, None):
                self._structure_lost(s)  # [4주차] 자폭 장치 증강

    # 보스 접촉 즉시 파괴
    def destroy_structure(self, s):
        """즉시 파괴 (보스 접촉)"""
        if self.structures.pop(s.cell, None):
            self.notice(s.box.center, P.NOTICE_DESTROYED)
            self._structure_lost(s)  # [4주차]

    def _structure_lost(self, s):
        """[4주차] 건축물이 부서졌음을 Game에 알림 (건축가 '자폭 장치' 증강이 폭발을 일으킴)"""
        if self.on_structure_lost is not None:
            self.on_structure_lost(s)

    # 몬스터 이동을 막는 구조물 찾기
    def blocking_structure(self, pos, radius):
        """반지름 radius인 원이 pos에 있을 때 겹치는 구조물 (없으면 None)"""
        for s in self.structures.values():
            if s.box.nearest_point(pos).distance_to(pos) < radius - 1e-6:
                return s
        return None

    def sniper_shot(self, start, end, atk):
        """궤적 위 거점 앞에 구조물이 있으면 구조물이 대신 맞는다"""
        best, best_d = None, float("inf")
        for s in self.structures.values():
            hit = s.box.clip_segment(start, end)
            if hit is not None:
                d = start.distance_to(hit)
                if d < best_d:
                    best, best_d = (s, hit), d
        stop = best[1] if best else end
        self.event(P.EV_SNIPER, sx=round(start.x, 2), sy=round(start.y, 2),
                   ex=round(stop.x, 2), ey=round(stop.y, 2), blocked=best is not None)  # fmt: skip
        if best:
            self.hit_structure(best[0], atk)
        else:
            self.hit_base(atk, end)

    def artillery_blast(self, pos, radius, atk, src):
        """포격: 거점, 주변 구조물, 플레이어에게 피해 (몬스터는 피해 없음)"""
        self.event(P.EV_EXPLOSION, x=round(pos.x, 2), y=round(pos.y, 2), r=radius, src=src)
        if self.base.circle_hits(pos, radius):
            self.hit_base(atk, pos)
        for s in list(self.structures.values()):
            if s.box.circle_hits(pos, radius):
                self.hit_structure(s, atk)
        for p in self.alive_players():
            if pos.distance_to((p.x, p.y)) <= radius + p.radius:
                self.hit_player(p, atk)

    def queue_explosion(self, pos, radius, atk, src_monster, hit_structs, src):
        self.pending_explosions.append((Vec(pos), radius, atk, src_monster, hit_structs, src))

    def process_pending(self):
        """자폭 연쇄 폭발 / 수송형 스폰을 순서대로 처리"""
        while self.pending_explosions or self.pending_spawns:
            if self.pending_explosions:
                pos, radius, atk, src_m, hit_structs, src = self.pending_explosions.pop(0)
                self.event(P.EV_EXPLOSION, x=round(pos.x, 2), y=round(pos.y, 2), r=radius, src=src)
                if hit_structs:
                    for s in list(self.structures.values()):
                        if s.box.circle_hits(pos, radius):
                            self.hit_structure(s, atk)
                for p in self.alive_players():
                    if pos.distance_to((p.x, p.y)) <= radius + p.radius:
                        self.hit_player(p, atk)
                for m in list(self.monsters):
                    if m is not src_m and not m.remove and m.pos.distance_to(pos) <= radius + m.radius:
                        m.take_damage(atk, pos)  # 폭발 중심 = 피해가 온 방향
            else:
                cls, pos = self.pending_spawns.pop(0)
                self.spawn(cls, pos)

    # ------------------------------------------------------------
    # 투사체
    # ------------------------------------------------------------
    def add_bullet(self, pos, direction, max_dist, atk, hits, src, speed=None):
        if direction.length_squared() == 0:
            return None
        b = Bullet(self.new_id(), pos, direction, max_dist, atk, hits, src, speed)
        self.bullets.append(b)
        return b

    def add_lob(self, start, target, atk, radius, kind, owner=None):
        lob = Lob(self.new_id(), start, target, atk, radius, kind, owner)
        self.lobs.append(lob)
        return lob

    def update_bullets(self, dt):
        for b in self.bullets:
            # [완성본] 한 틱 이동을 BULLET_SUBSTEP 이하로 나눠서 판정 (빠른 플레이어 탄 터널링 방지)
            total = b.vel * dt
            steps = max(1, int(total.length() / BULLET_SUBSTEP) + 1)
            for _ in range(steps):
                if b.dead:
                    break
                self._step_bullet(b, total / steps)
        self.bullets = [b for b in self.bullets if not b.dead]

    def _step_bullet(self, b, step):
        """탄환 하나를 step만큼 움직이고 맞은 대상을 처리"""
        if True:  # (원래 반복문 안의 코드를 그대로 쓰려고 들여쓰기 유지)
            b.pos = b.pos + step
            b.travelled += step.length()
            if b.travelled >= b.max_dist or not self.map_box.contains(b.pos):
                b.dead = True
                return
            if b.far_bonus:  # [완성본 추가] 정찰가: 멀리 날아갈수록 피해 증가
                extra = max(0.0, b.travelled - C.SCOUT_FAR_START)
                b.atk = b.base_atk * (1 + b.far_bonus * extra)
            if b.hits == "monster":
                for m in self.monsters:
                    if not m.remove and m.id not in b.hit_ids and m.hit_test(b):
                        self._player_bullet_hit(b, m)
                        if b.pierce > 0:  # [4주차] 차지샷: 남은 관통 수만큼 계속 날아감
                            b.pierce -= 1
                            b.hit_ids.add(m.id)
                        else:
                            b.dead = True
                        break
            elif b.hits == "player":
                for p in self.alive_players():
                    if b.pos.distance_to((p.x, p.y)) <= p.radius + b.radius:
                        self.hit_player(p, b.atk)
                        b.dead = True
                        break
            elif b.hits == "structure":
                for s in list(self.structures.values()):
                    if s.box.contains(b.pos):
                        self.hit_structure(s, b.atk)
                        b.dead = True
                        break
            elif self.base.contains(b.pos):
                self.hit_base(b.atk, b.pos)
                b.dead = True

    def _player_bullet_hit(self, b, m):
        """[4주차] 플레이어(포탑 포함) 탄이 몬스터에 맞음.
        집중 공격 표시가 있으면 표시한 사람이 아닌 아군의 피해를 배율만큼 키운 뒤 맞히고,
        증강 효과(둔화·흡혈·넉백·유탄·표시)는 Game의 on_bullet_hit에 맡김"""
        atk = b.atk
        mark = self.marks.get(m.id)
        if mark is not None and (b.owner is None or b.owner.id != mark[0]):
            atk *= mark[2]
        b.atk, original = atk, b.atk  # on_bullet_hit은 bullet.atk를 읽으므로 잠시 바꿨다가 되돌림
        m.on_bullet_hit(b)
        b.atk = original
        if b.owner is not None and self.on_bullet_hit is not None:
            self.on_bullet_hit(b, m, atk)

    def update_turrets(self, dt):
        """[4주차] 포탑: 사거리 안 가장 가까운 몬스터에게 자동 사격 (탄은 플레이어 탄과 같은 모양)"""
        cfg = C.BUILDS["turret"]
        for s in list(self.structures.values()):
            if s.kind != "turret":
                continue
            s.fire_cd = max(0.0, s.fire_cd - dt)
            if s.fire_cd > 0:
                continue
            center = s.box.center
            target, best = None, cfg["range"]
            for m in self.monsters:
                d = m.pos.distance_to(center)
                if not m.remove and d <= best:
                    target, best = m, d
            if target is not None:
                s.fire_cd = 1.0 / cfg["rate"]
                self.add_bullet(center, target.pos - center, cfg["range"] + 1, cfg["damage"],
                                "monster", "p", speed=C.PLAYER_BULLET_SPEED)

    def update_lobs(self, dt):
        for lob in self.lobs:
            lob.t += dt
            if not lob.landed:
                continue
            if lob.kind in (P.LOB_BLAST, P.LOB_SPORE):
                self.artillery_blast(lob.target, lob.radius, lob.atk,
                                     "spore" if lob.kind == P.LOB_SPORE else "artillery")  # fmt: skip
                if lob.kind == P.LOB_SPORE:  # 보스 포자탄: 착탄 후 좀비 소환
                    lob.owner.release_spores(lob.target)
            else:
                o = lob.owner
                self.puddles.append(Puddle(self.new_id(), lob.target, lob.radius, lob.atk,
                                           o.PUDDLE_DURATION, o.PUDDLE_TICK))  # fmt: skip
        self.lobs = [lob for lob in self.lobs if not lob.landed]
        # [완성본 추가] 수류탄: 착탄하면 범위 안 몬스터에게만 피해
        for g in self.grenades:
            g.t += dt
            if g.t >= g.flight:
                self.event(P.EV_EXPLOSION, x=round(g.target.x, 2), y=round(g.target.y, 2),
                           r=g.radius, src="grenade")
                for m in list(self.monsters):
                    if not m.remove and m.pos.distance_to(g.target) <= g.radius + m.radius:
                        m.take_damage(g.atk, g.target)
        self.grenades = [g for g in self.grenades if g.t < g.flight]

    def update_mines(self):
        """[완성본 추가] 지뢰: 몬스터가 밟으면 폭발 (몬스터에게만 피해)"""
        cfg = C.SKILLS["mine"]
        for mine in list(self.mines):
            if any(not m.remove and m.pos.distance_to(mine.pos) <= cfg["trigger"] + m.radius
                   for m in self.monsters):
                self.mines.remove(mine)
                self.event(P.EV_EXPLOSION, x=round(mine.pos.x, 2), y=round(mine.pos.y, 2),
                           r=cfg["radius"], src="mine")
                for m in list(self.monsters):
                    if not m.remove and m.pos.distance_to(mine.pos) <= cfg["radius"] + m.radius:
                        m.take_damage(mine.atk, mine.pos)

    def update_puddles(self, dt):
        for pd in self.puddles:
            pd.t_left -= dt
        self.puddles = [p for p in self.puddles if p.t_left > 0]
        for p in self.alive_players():
            inside = [pd for pd in self.puddles if pd.pos.distance_to((p.x, p.y)) <= pd.r + p.radius]
            if inside and p.puddle_cd <= 0:
                self.hit_player(p, max(pd.atk for pd in inside))
                p.puddle_cd = min(pd.tick for pd in inside)

    # ------------------------------------------------------------
    # 위치 정리
    # ------------------------------------------------------------
    def clamp_to_map(self, pos, r):
        pos.x = clamp(pos.x, r, MAP_W - r)
        pos.y = clamp(pos.y, r, MAP_H - r)

    def separate(self):
        """몬스터끼리 겹치지 않게 살짝 밀어냄 (보스는 밀리지 않음)"""
        alive = [m for m in self.monsters if not m.remove and not getattr(m, "charging", False)]
        for i, a in enumerate(alive):
            for b in alive[i + 1:]:
                d = b.pos - a.pos
                dist = d.length()
                overlap = a.radius + b.radius - dist
                if overlap <= 0 or (a.HEAVY and b.HEAVY):
                    continue
                if dist < 1e-6:
                    d, dist = Vec(1, 0).rotate(b.id * 37 % 360), 1.0
                push = d / dist * overlap * 0.5
                if a.HEAVY:
                    b.pos = b.pos + push * 2
                elif b.HEAVY:
                    a.pos = a.pos - push * 2
                else:
                    a.pos = a.pos - push
                    b.pos = b.pos + push

    def push_out_of_structures(self):
        """넉백 / 밀어내기 등으로 구조물 안에 들어간 몬스터를 밖으로 빼냄"""
        for m in self.monsters:
            if m.remove or m.HEAVY:
                continue
            for s in self.structures.values():
                r = s.box
                near = r.nearest_point(m.pos)
                d = m.pos - near
                dist = d.length()
                if dist >= m.radius:
                    continue
                if dist > 1e-6:
                    m.pos = near + d / dist * m.radius
                else:  # 중심이 구조물 안: 가장 가까운 변 밖으로
                    m.pos = min([
                        (m.pos.x - r.left, Vec(r.left - m.radius, m.pos.y)),
                        (r.right - m.pos.x, Vec(r.right + m.radius, m.pos.y)),
                        (m.pos.y - r.top, Vec(m.pos.x, r.top - m.radius)),
                        (r.bottom - m.pos.y, Vec(m.pos.x, r.bottom + m.radius)),
                    ], key=lambda o: o[0])[1]  # fmt: skip

    # ------------------------------------------------------------
    # 매 틱
    # ------------------------------------------------------------
    def update_players(self, dt):
        """몬스터가 건 효과(넉백, 장판 쿨타임)만 처리. 일반 이동은 game.py 담당"""
        for p in self.players.values():
            if not p.in_world:
                continue
            p.puddle_cd = max(0.0, p.puddle_cd - dt)
            if p.kb_t > 0:
                p.x += p.kb_vel.x * dt
                p.y += p.kb_vel.y * dt
                p.kb_t -= dt
                p.x = clamp(p.x, p.radius, MAP_W - p.radius)
                p.y = clamp(p.y, p.radius, MAP_H - p.radius)

    def update(self, dt):
        self.update_players(dt)
        for m in list(self.monsters):
            if not m.remove:
                m.update(dt)
        self.separate()
        self.push_out_of_structures()
        self.update_turrets(dt)  # [4주차] 포탑 사격
        self.update_bullets(dt)
        self.update_lobs(dt)
        self.update_puddles(dt)
        self.update_mines()  # [완성본 추가]
        self.process_pending()
        self.monsters = [m for m in self.monsters if not m.remove]
        # [4주차] 남은 시간 줄이기: 거점 무적, 집중 공격 표시 (죽은 몬스터의 표시는 지움)
        self.base_invuln_t = max(0.0, self.base_invuln_t - dt)
        alive_ids = {m.id for m in self.monsters}
        self.marks = {mid: [owner, t - dt, mul] for mid, (owner, t, mul) in self.marks.items()
                      if t - dt > 0 and mid in alive_ids}

    @staticmethod
    def _boss_row(m):
        """[완성본] boss_info의 max_hp를 보정된 체력으로 바꿔 보냄"""
        info = m.boss_info()
        info["max_hp"] = round(getattr(m, "max_hp", info["max_hp"]), 1)
        return info

    def state_fields(self):
        """state 메시지에 추가할 칸들"""
        return {
            "monsters": [m.state_row() for m in self.monsters],
            "bosses": [self._boss_row(m) for m in self.monsters if m.KIND in P.BOSS_KINDS],
            "lanes": [row for m in self.monsters for row in m.lanes()],
            "cones": [row for m in self.monsters for row in m.cones()],
            "base": [round(max(self.base_hp, 0), 2), self.base_max_hp],
            "structures": [s.state_row() for s in self.structures.values()],
            "bullets": [b.state_row() for b in self.bullets],
            "lobs": [lob.state_row() for lob in self.lobs + self.grenades],
            "mines": [m.state_row() for m in self.mines],  # [완성본 추가]
            "puddles": [pd.state_row() for pd in self.puddles],
        }
