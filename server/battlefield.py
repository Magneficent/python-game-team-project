"""전투 필드 (서버 전용). 거점·구조물·몬스터·투사체·장판과 피해 처리를 담당한다.

- game.Game이 self.field = Battlefield(self.players)로 들고, 매 틱 update(dt)를 부른다.
- 한 번만 일어나는 연출(피해 숫자, 폭발 등)은 self.events에 쌓고,
  Game이 take_events()로 꺼내 event 메시지로 보낸다.
- state 메시지에 들어갈 칸은 state_fields()가 만든다.
- 형식: MOSTER_TEST/몬스터_통신_형식_초안.pdf (검토 전 초안)
- 모든 좌표·거리는 타일 단위.
- 밸런스(server/balance.py): 게임 진행 담당이 웨이브 시작 때 set_wave(n)을 부른다.
  새로 생기는 몬스터의 HP / def가 그 웨이브 기준으로 정해지고,
  몬스터가 플레이어에게 주는 피해에 × H/100이 붙는다 (거점·구조물 피해는 그대로).

[몬스터 파트가 아닌 부분 - 테스트·상속용 임시 구현]
이 파일은 몬스터(좀비) 파트 담당이 만들었다. 거점·플레이어·구조물·맵은 각 담당이 구현하기 전까지
몬스터를 테스트하려고 임시로 넣은 것이다.
- 값: server/dummy_data.py (DUMMY_MAP / DUMMY_BASE / DUMMY_STRUCTURE / DUMMY_PLAYER)
- 동작: [임시-거점] / [임시-플레이어] / [임시-구조물] / [임시-맵] 태그가 붙은 함수
  교체할 때는 함수 이름·인자를 유지하면 몬스터 코드(server/monsters.py)는 바꾸지 않아도 된다.
- 찾기: grep -rnF "[임시-" server client
"""

from common import protocol as P
from server.balance import BLAST_VS_MONSTER_RATIO, calc_damage, clamp_wave, player_damage_mul, wave_a
from server.dummy_data import DUMMY_BASE, DUMMY_MAP, DUMMY_PLAYER, DUMMY_STRUCTURE
from server.geom import Box, Vec, clamp
from server.monsters import KNOCKBACK_TIME, MONSTER_CLASSES

# ---------------------------------------------------------------
# [임시-맵/거점/구조물/플레이어] 다른 파트 값 (server/dummy_data.py에서 가져옴)
# ---------------------------------------------------------------
MAP_W, MAP_H = DUMMY_MAP["w"], DUMMY_MAP["h"]  # 맵 크기(타일)
BASE_HP, BASE_DEF = DUMMY_BASE["hp"], DUMMY_BASE["def"]
STRUCT_HP, STRUCT_DEF = DUMMY_STRUCTURE["hp"], DUMMY_STRUCTURE["def"]
PLAYER_RADIUS = DUMMY_PLAYER["radius"]  # 플레이어 몸 반지름(타일)

# ---------------------------------------------------------------
# 몬스터 파트 테스트용 값 (기획서에 없는 부분 - 팀에서 정하면 바꾼다)
# ---------------------------------------------------------------
BULLET_SPEED = 10  # 직선 탄환 속도(초당 타일)
BULLET_RADIUS = 0.1  # 탄환 반지름(타일)
LOB_FLIGHT_TIME = 1.0  # 포물선 공격 비행 시간(초)


# [임시-구조물] 건축 담당 구현 전까지 몬스터 테스트용 (몬스터는 cell / box / hp / id만 씀)
class Structure:
    """플레이어가 지은 방어 시설 (1칸)"""

    def __init__(self, sid, cell):
        self.id = sid
        self.cell = cell
        self.box = Box(cell[0], cell[1], 1, 1)
        self.hp = STRUCT_HP

    def state_row(self):
        return [self.id, self.cell[0], self.cell[1], round(max(self.hp, 0), 2)]


class Bullet:
    """직선 탄환. hits = 'player' | 'base' | 'monster' | 'structure'"""

    def __init__(self, bid, pos, direction, max_dist, atk, hits, src):
        self.id = bid
        self.pos = Vec(pos)
        self.vel = direction.normalize() * BULLET_SPEED
        self.max_dist = max_dist
        self.travelled = 0.0
        self.atk = atk
        self.hits = hits
        self.src = src  # 쏜 주체: 플레이어면 "p", 몬스터면 kind 코드
        self.radius = BULLET_RADIUS
        self.dead = False

    def state_row(self):
        return [self.id, self.src, round(self.pos.x, 2), round(self.pos.y, 2)]


class Lob:
    """포물선 공격. kind = LOB_BLAST(포격형) | LOB_PUDDLE(장판형) | LOB_SPORE(보스 포자탄)"""

    def __init__(self, lid, start, target, atk, radius, kind, owner):
        self.id = lid
        self.start = Vec(start)
        self.target = Vec(target)
        self.atk = atk
        self.radius = radius
        self.kind = kind
        self.owner = owner  # 쏜 몬스터 (장판 수치 / 포자 소환용)
        self.t = 0.0

    @property
    def landed(self):
        return self.t >= LOB_FLIGHT_TIME

    def state_row(self):
        return [self.id, self.kind, round(self.start.x, 2), round(self.start.y, 2),
                round(self.target.x, 2), round(self.target.y, 2),
                round(min(self.t / LOB_FLIGHT_TIME, 1.0), 2)]  # fmt: skip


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
        self.map_box = Box(0, 0, MAP_W, MAP_H)  # [임시-맵]
        # [임시-거점] 거점 위치·크기·체력 (몬스터는 base(Box), base_hp만 씀)
        self.base = Box(DUMMY_BASE["x"], DUMMY_BASE["y"], DUMMY_BASE["w"], DUMMY_BASE["h"])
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
        self.wave = 1  # 현재 웨이브 (set_wave로 바꿈)
        self.gold_kills = 0  # 골드를 주는 몬스터 처치 수 (take_gold_kills로 꺼냄)

    # ------------------------------------------------------------
    # 웨이브 / 골드 (게임 진행·상점 담당이 부름)
    # ------------------------------------------------------------
    def set_wave(self, wave):
        """웨이브 시작 때 부른다. 이후 생기는 몬스터의 HP / def, 플레이어 피해 배율이 바뀜"""
        self.wave = clamp_wave(wave)

    def take_gold_kills(self):
        """지난번 이후 골드를 주는 몬스터를 몇 마리 잡았는지 (골드 = 수 × balance.KILL_GOLD)"""
        n, self.gold_kills = self.gold_kills, 0
        return n

    def new_id(self):
        i = self._next_id
        self._next_id += 1
        return i

    # ------------------------------------------------------------
    # 플레이어
    # ------------------------------------------------------------
    def alive_players(self):
        return [p for p in self.players.values() if p.hp > 0]

    def nearest_player(self, pos):
        best, best_d = None, float("inf")
        for p in self.alive_players():
            d = pos.distance_to((p.x, p.y))
            if d < best_d:
                best, best_d = p, d
        return best

    # [임시-플레이어] 플레이어 담당 구현 전까지 몬스터 테스트용 (몬스터가 플레이어에게 피해)
    def hit_player(self, player, atk):
        if player is None or player.hp <= 0:
            return
        atk *= player_damage_mul(self.wave)  # 플레이어에게만 × H/100 (상점 체력 강화에 맞춤)
        dmg = calc_damage(atk, player.defense)
        player.hp -= dmg
        self.damage_event(P.DMG_PLAYER, (player.x, player.y), dmg)

    # [임시-플레이어] 돌진 넉백 (플레이어 이동 담당과 kb_vel / kb_t 약속 유지)
    def knockback_player(self, player, direction, dist_tiles):
        if direction.length_squared() == 0:
            return
        player.kb_vel = direction.normalize() * dist_tiles / KNOCKBACK_TIME
        player.kb_t = KNOCKBACK_TIME

    # [임시-플레이어] 플레이어 사격 담당 구현 전까지 테스트용
    def add_player_bullet(self, player, aim, atk, max_dist):
        """플레이어 사격용 (on_input에서 사격을 구현할 때 부르면 됨)"""
        return self.add_bullet((player.x, player.y), Vec(aim), max_dist, atk, "monster", "p")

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
        self.monsters.append(m)
        return m

    def queue_spawn(self, cls, pos):
        self.pending_spawns.append((cls, Vec(pos)))

    # [임시-구조물] 건축 담당 구현 전까지 테스트용
    def add_structure(self, cell):
        """구조물 설치 (on_build에서 부르면 됨). 못 지으면 None"""
        s = Structure(self.new_id(), cell)
        if (cell in self.structures or s.box.overlaps(self.base)
                or not (0 <= cell[0] < MAP_W and 0 <= cell[1] < MAP_H)):  # fmt: skip
            return None
        self.structures[cell] = s
        return s

    # [임시-구조물]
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
        if m.gives_gold:
            self.gold_kills += 1

    def take_events(self):
        out, self.events = self.events, []
        return out

    # ------------------------------------------------------------
    # 피해
    # ------------------------------------------------------------
    # [임시-거점] 거점 담당 구현 전까지 몬스터 테스트용 (몬스터가 거점에 피해)
    def hit_base(self, atk, pos):
        if self.base_hp <= 0:
            return
        dmg = calc_damage(atk, BASE_DEF)
        self.base_hp -= dmg
        self.damage_event(P.DMG_BASE, pos, dmg)
        if self.base_hp <= 0 and self.game_over_reason is None:
            self.game_over_reason = P.GO_BASE_DESTROYED

    # [임시-거점] 보스가 거점에 도달 -> 거점 체력 전부 소실 (패배 처리는 게임 진행 담당과 맞출 것)
    def base_destroyed_by(self, monster):
        """보스가 거점에 도달: 거점 남은 체력 전부 소실"""
        if self.base_hp > 0:
            self.damage_event(P.DMG_BASE, self.base.center, self.base_hp)
            self.base_hp = 0
            self.game_over_reason = P.GO_BOSS_REACHED_BASE

    # [임시-구조물] 몬스터가 구조물에 피해
    def hit_structure(self, s, atk):
        if s.hp <= 0:
            return
        dmg = calc_damage(atk, STRUCT_DEF)
        s.hp -= dmg
        self.damage_event(P.DMG_STRUCTURE, s.box.center, dmg)
        if s.hp <= 1e-9:
            self.structures.pop(s.cell, None)

    # [임시-구조물] 보스 접촉 즉시 파괴
    def destroy_structure(self, s):
        """즉시 파괴 (보스 접촉)"""
        if self.structures.pop(s.cell, None):
            self.notice(s.box.center, P.NOTICE_DESTROYED)

    # [임시-구조물] 몬스터 이동을 막는 구조물 찾기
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
                m_atk = BLAST_VS_MONSTER_RATIO * wave_a(self.wave)  # 몬스터에게는 1.2 × A
                for m in list(self.monsters):
                    if m is not src_m and not m.remove and m.pos.distance_to(pos) <= radius + m.radius:
                        m.take_damage(m_atk, pos)  # 폭발 중심 = 피해가 온 방향
            else:
                cls, pos = self.pending_spawns.pop(0)
                self.spawn(cls, pos)

    # ------------------------------------------------------------
    # 투사체
    # ------------------------------------------------------------
    def add_bullet(self, pos, direction, max_dist, atk, hits, src):
        if direction.length_squared() == 0:
            return None
        b = Bullet(self.new_id(), pos, direction, max_dist, atk, hits, src)
        self.bullets.append(b)
        return b

    def add_lob(self, start, target, atk, radius, kind, owner=None):
        lob = Lob(self.new_id(), start, target, atk, radius, kind, owner)
        self.lobs.append(lob)
        return lob

    def update_bullets(self, dt):
        for b in self.bullets:
            step = b.vel * dt
            b.pos = b.pos + step
            b.travelled += step.length()
            if b.travelled >= b.max_dist or not self.map_box.contains(b.pos):
                b.dead = True
                continue
            if b.hits == "monster":
                for m in self.monsters:
                    if not m.remove and m.hit_test(b):
                        m.on_bullet_hit(b)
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
        self.bullets = [b for b in self.bullets if not b.dead]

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
    # [임시-맵]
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
    # [임시-플레이어] 플레이어 이동 담당 구현 전까지: 몬스터가 건 효과(넉백, 장판 쿨타임)만 처리
    def update_players(self, dt):
        """몬스터가 건 효과(넉백, 장판 쿨타임)만 처리. 일반 이동은 game.py 담당"""
        for p in self.players.values():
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
        self.update_bullets(dt)
        self.update_lobs(dt)
        self.update_puddles(dt)
        self.process_pending()
        self.monsters = [m for m in self.monsters if not m.remove]

    def state_fields(self):
        """state 메시지에 추가할 칸들"""
        return {
            "monsters": [m.state_row() for m in self.monsters],
            "bosses": [m.boss_info() for m in self.monsters if m.KIND in P.BOSS_KINDS],
            "lanes": [row for m in self.monsters for row in m.lanes()],
            "cones": [row for m in self.monsters for row in m.cones()],
            "base": [round(max(self.base_hp, 0), 2), self.base_max_hp],
            "structures": [s.state_row() for s in self.structures.values()],
            "bullets": [b.state_row() for b in self.bullets],
            "lobs": [lob.state_row() for lob in self.lobs],
            "puddles": [pd.state_row() for pd in self.puddles],
        }
