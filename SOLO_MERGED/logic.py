# [작성: AI(Claude)] 시험용 뼈대: Player, Wall, Bullet 클래스와 Game의 __init__(웨이브 상태 제외)·say·build_wall·update
# 몬스터 파트 게임 규칙 (SOLO_MONSTER/logic.py를 UI 폴더 용어·타일 단위로 옮김)
# 플레이어 이동·맵 충돌은 UI(main.py PreviewScene, MapView)가 하고, 여기서는 사격·벽·몬스터·웨이브만 한다.
# TEAM_PROMPT 규칙: pygame 화면·소리를 모름 (Vector2만 씀). 그래서 화면 없이 시험할 수 있다.
# 좌표는 모두 타일 단위. 거점(core)은 BASE_CENTER 중심의 사각형 (CORE_HALF)
import random

from pygame.math import Vector2 as Vec

import config as S
import monsters as M


def with_subject(word):
    #받침이 있으면 '이', 없으면 '가'를 붙임 (좀비 무리가, 장갑 행렬이)
    last = word[-1]
    has_final = "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 != 0
    return word + ("이" if has_final else "가")


class Player:
    def __init__(self, hp):
        self.pos = Vec(S.PREVIEW_SPAWN) #UI가 이 Vector2를 그대로 움직임 (같은 객체를 씀)
        self.radius = S.PLAYER_RADIUS
        self.hp = self.max_hp = hp
        self.aim = Vec(1, 0)
        self.fire_t = 0.0


class Wall:
    def __init__(self, pos):
        self.pos = Vec(pos) #칸 가운데
        self.hp = S.WALL_HP


class Bullet:
    def __init__(self, pos, direction):
        self.pos = Vec(pos)
        self.vel = direction * S.BULLET_SPEED
        self.damage = S.BULLET_DAMAGE
        self.alive = True


class Game:
    def __init__(self, player_hp=None, stage=1):
        if player_hp is None:
            player_hp = S.CHARACTERS[S.DEFAULT_CHARACTER]["hp"]
        self.player = Player(player_hp)
        self.core_pos = Vec(S.BASE_CENTER)
        self.core_hp = S.CORE_HP
        self.walls = []
        self.bullets = []
        self.monsters = []
        self.effects = [] #[몬스터 연결] 그리기용 효과 (폭발, 사망 모션, 구덩이 등). monster_draw가 그림
        self.events = [] #소리 이벤트 (종류, 동작, 위치). main.py가 monster_sound로 재생하고 비움
        self.notice, self.notice_t = "", 0.0
        self.gold = S.START_GOLD
        self.phase = S.PHASE_SHOP #PHASE_SHOP(쉬는 시간) / PHASE_WAVE / win / lose
        self.god = False #시험용: True면 플레이어·거점이 피해를 받지 않음
        #웨이브 상태
        self.stage = stage #UI에서 고른 스테이지 (1~5)
        self.waves = S.STAGES[stage - 1]["waves"] #이 스테이지의 웨이브 5개
        self.wave = 0
        self.timer = S.FIRST_BREAK #쉬는 시간 남은 초
        self.wave_t = 0.0 #웨이브 시작 뒤 지난 시간
        self.queue = [] #아직 안 나온 일반 몬스터 종류
        self.spawn_t = 0.0
        self.warns = [] #예고 중인 보스·무리: {"what", "kind", "pos", "t"(남은 초)}
        self.elite_warned = self.boss_warned = False
        self.hunt = None #토벌 중인 보스 kind ('iron' / 'nest')
        self.elite_members, self.elite_max_hp, self.elite_name = [], 0, ""

    def say(self, text):
        self.notice, self.notice_t = text, 2.5

    # ---------- 몬스터가 부르는 함수 [몬스터 연결] ----------
    def hurt_player(self, amount):
        if not self.god:
            self.player.hp = max(0, self.player.hp - amount)

    def push_player(self, v):
        #넉백: 벽·맵 밖으로는 밀리지 않음. UI와 같은 Vector2를 쓰므로 바꿔 끼우지 않고 값만 바꿈
        new = self.player.pos + v
        M.clamp_to_map(new, self.player.radius)
        blocked = getattr(self, "player_blocked", None) #UI 맵 장애물 판정 (UI가 넣어 줌. 시험에서는 없음)
        if M.wall_at(self, new, self.player.radius) is None and not (blocked and blocked(new)):
            self.player.pos.update(new)

    # ---------- 몸 충돌 ----------
    def pushable(self, m):
        #걷거나 퓨즈 중인 일반 몬스터만 밀림
        return m.kind not in S.BODY["heavy"] and m.mode in S.BODY["pushable_modes"]

    def shove_monster(self, m, v):
        #몬스터를 v만큼 옮김. 벽 안·맵 밖·거점 안으로는 밀리지 않음
        new = m.pos + v
        M.clamp_to_map(new, m.radius)
        if M.wall_at(self, new, m.radius) is not None:
            return
        if M.touching_core(self, new, m.radius) and not M.touching_core(self, m.pos, m.radius):
            return
        m.pos = new

    def separate_bodies(self, dt):
        #1) 몬스터끼리 겹치면 서로 밀어냄 2) 플레이어와 몬스터 (보스는 통과 못 함, 일반 몬스터는 살짝 밀림)
        b = S.BODY
        bodies = [m for m in self.monsters if not m.dead]
        for i, a in enumerate(bodies):
            for c in bodies[i + 1:]:
                d = c.pos - a.pos
                dist = d.length()
                over = a.radius + c.radius - dist
                if over <= 0:
                    continue
                wa = 1 / a.radius ** 2 if self.pushable(a) else 0.0 #작을수록 가벼움
                wc = 1 / c.radius ** 2 if self.pushable(c) else 0.0
                if wa + wc == 0:
                    continue
                n = d / dist if dist > 1e-6 else Vec(1, 0).rotate(i * 137.5) #같은 자리면 아무 방향으로
                move = min(over, b["monster_push"] * dt)
                if wa:
                    self.shove_monster(a, -n * move * wa / (wa + wc))
                if wc:
                    self.shove_monster(c, n * move * wc / (wa + wc))
        p = self.player
        for m in bodies:
            d = p.pos - m.pos
            dist = d.length()
            over = p.radius + m.radius - b["slack"] - dist
            if over <= 0:
                continue
            n = d / dist if dist > 1e-6 else (-m.face if m.face.length_squared() else Vec(1, 0))
            if m.kind in b["heavy"]:
                self.push_player(n * over) #보스 몸은 통과 못 함
                continue
            moved = 0.0
            if self.pushable(m):
                moved = min(over / 2, b["shove"] * dt)
                self.shove_monster(m, -n * moved)
            self.push_player(n * min(over - moved, b["player_push"] * dt))

    def hurt_core(self, amount):
        if not self.god:
            self.core_hp = max(0, self.core_hp - amount)

    def add_effect(self, name, pos, **extra):
        e = {"name": name, "pos": Vec(pos), "t": 0.0, "dur": S.EFFECT_TIME.get(name, 0.6)}
        e.update(extra)
        self.effects.append(e)

    # ---------- 몬스터 넣기 [몬스터 연결] ----------
    def spawn_monster(self, kind, pos):
        m = M.Monster(kind, pos)
        self.monsters.append(m)
        return m

    def spawn_boss(self, kind, pos):
        #kind: 'iron' = 철갑 파쇄자, 'nest' = 독성 둥지 (pos에 바로 나타남. 예고는 웨이브 쪽에서)
        b = M.IronCrusher(pos) if kind == "iron" else M.ToxicNest(self, pos)
        self.monsters.append(b)
        return b

    def nest_start_point(self, angle):
        #독성 둥지가 나선을 시작하는 자리 (거점 중심에서 NEST start_radius, angle 방향)
        return self.core_pos + Vec(S.NEST["start_radius"], 0).rotate(angle)

    # ---------- 벽 ----------
    def build_wall(self, pos):
        #pos(타일 좌표)가 있는 칸 가운데에 벽. 거점 위·같은 칸에는 못 지음
        p = Vec(int(pos[0]) + 0.5, int(pos[1]) + 0.5)
        if M.out_of_map(p, S.WALL_RADIUS) or M.touching_core(self, p, S.WALL_RADIUS):
            return False
        if any(w.pos == p for w in self.walls):
            return False
        self.walls.append(Wall(p))
        return True

    # ---------- 한 프레임 ----------
    def update(self, dt, aim, shooting):
        #aim: 조준 방향, shooting: 사격 버튼을 누르고 있는지 (이동은 UI가 이미 함)
        self.notice_t = max(0.0, self.notice_t - dt)
        for e in self.effects:
            e["t"] += dt
        self.effects = [e for e in self.effects if e["t"] < e["dur"]]
        if self.phase in ("win", "lose"):
            return

        p = self.player
        if aim.length_squared() > 0:
            p.aim = aim.normalize()
        p.fire_t -= dt
        if shooting and p.fire_t <= 0:
            p.fire_t = 1 / S.FIRE_RATE
            self.bullets.append(Bullet(p.pos + p.aim * (p.radius + S.BULLET_RADIUS), p.aim))

        self.update_wave(dt)

        for m in list(self.monsters): #[몬스터 연결] 몬스터가 새 몬스터를 넣을 수 있어서 복사본으로 돎
            if not m.dead:
                m.update(self, dt)
        self.separate_bodies(dt)

        for b in self.bullets: #[몬스터 연결] 총알 -> 몬스터 (can_hit이 False면 지나감)
            b.pos += b.vel * dt
            if M.out_of_map(b.pos, 0):
                b.alive = False
                continue
            for m in list(self.monsters):
                if not m.dead and m.can_hit() and M.touching(b.pos, S.BULLET_RADIUS, m.pos, m.radius):
                    M.sound(self, "bullet", "hit", b.pos)
                    m.take_damage(self, b.damage, b.vel)
                    b.alive = False
                    break
        self.bullets = [b for b in self.bullets if b.alive]

        for m in self.monsters: #[몬스터 연결] 죽은 몬스터 정리 + 골드
            if m.dead and not m.no_reward:
                self.gold += m.gold
        self.monsters = [m for m in self.monsters if not m.dead]
        self.walls = [w for w in self.walls if w.hp > 0]

        if self.core_hp <= 0 or p.hp <= 0:
            self.phase = "lose"

    # =================================================================
    # 웨이브 진행
    #   웨이브별 몬스터 등장, 1스테이지 5웨이브 '좀비 무리', 보스 예고·등장, 토벌 성공 알림
    # =================================================================
    def update_wave(self, dt):
        if self.phase == S.PHASE_SHOP:
            self.timer -= dt
            if self.timer <= 0:
                self.start_wave()
            return
        if self.phase != S.PHASE_WAVE:
            return
        cfg = self.waves[self.wave - 1]
        self.wave_t += dt
        #일반 몬스터: 0.7초마다 한 마리씩 맵 가장자리에서
        self.spawn_t -= dt
        if self.queue and self.spawn_t <= 0:
            self.spawn_t = S.SPAWN_EVERY
            kind = self.queue.pop(0)
            self.spawn_monster(kind, self.edge_point(S.MONSTERS[kind]["radius"]))
        #무리·보스 예고
        if cfg["elite"] and not self.elite_warned and self.wave_t >= S.ELITES[cfg["elite"]]["at"]:
            self.elite_warned = True
            pos = self.edge_point(S.ELITES[cfg["elite"]]["radius"])
            self.warns.append({"what": "elite", "kind": cfg["elite"], "pos": pos, "t": S.WARN_TIME})
            self.say(with_subject(S.ELITES[cfg["elite"]]["name"]) + " 다가옵니다!")
            M.sound(self, "tank", "groan") #예고 소리는 거리와 상관없이 들림
        if cfg["boss"] and not self.boss_warned and self.wave_t >= cfg["boss"][1]:
            self.boss_warned = True
            kind = cfg["boss"][0]
            pos = self.nest_start_point(random.uniform(0, 360)) if kind == "nest" else self.edge_point(S.IRON["radius"])
            self.warns.append({"what": "boss", "kind": kind, "pos": pos, "t": S.WARN_TIME})
            self.say(S.BOSS_NAMES[kind] + " 등장 예고!")
            M.sound(self, kind, "roar" if kind == "iron" else "groan")
        #예고가 끝나면 그 자리에 등장
        for w in self.warns:
            w["t"] -= dt
            if w["t"] <= 0:
                if w["what"] == "boss":
                    self.spawn_boss(w["kind"], w["pos"])
                    self.hunt = w["kind"]
                else:
                    self.spawn_elite(w["kind"], w["pos"])
        self.warns = [w for w in self.warns if w["t"] > 0]
        #토벌 성공 (둥지는 분열체까지 모두 사라져야)
        if self.hunt and not self.boss_alive():
            self.say(S.BOSS_NAMES[self.hunt] + " 토벌 성공!")
            self.hunt = None
        if self.elite_members and all(m.dead for m in self.elite_members):
            self.say(self.elite_name + " 격파!")
            self.elite_members = []
        #웨이브 끝: 다 나왔고, 예고도 없고, 남은 몬스터도 없음
        if (not self.queue and not self.warns and not self.monsters and not self.hunt and not self.elite_members
                and (not cfg["elite"] or self.elite_warned) and (not cfg["boss"] or self.boss_warned)):
            if self.wave >= len(self.waves):
                self.phase = "win"
                self.say("스테이지 {} 클리어!".format(self.stage))
            else:
                self.phase = S.PHASE_SHOP
                self.timer = S.BREAK_TIME
                self.say("웨이브 {} 클리어".format(self.wave))

    def start_wave(self):
        self.wave += 1
        self.phase = S.PHASE_WAVE
        self.wave_t = 0.0
        self.spawn_t = 0.0
        self.queue = [k for k, n in self.waves[self.wave - 1]["monsters"].items() for _ in range(n)]
        random.shuffle(self.queue)
        self.elite_warned = self.boss_warned = False
        self.say("웨이브 {} 시작".format(self.wave))

    def skip_break(self):
        #N키: 쉬는 시간을 끝내고 바로 다음 웨이브
        if self.phase == S.PHASE_SHOP:
            self.timer = 0

    def spawn_elite(self, name, pos):
        #무리: 예고한 자리에 뭉쳐서 나옴 (각자 자기 규칙대로 움직임)
        e = S.ELITES[name]
        kinds = [k for k, n in e["members"].items() for _ in range(n)]
        inward = M.toward(pos, self.core_pos)
        side = Vec(-inward.y, inward.x)
        self.elite_members = []
        for i, kind in enumerate(kinds):
            p = pos + side * ((i % 4) - 1.5) * e["spacing"] - inward * (i // 4) * e["spacing"]
            M.clamp_to_map(p, S.MONSTERS[kind]["radius"])
            self.elite_members.append(self.spawn_monster(kind, p))
        self.elite_max_hp = sum(m.max_hp for m in self.elite_members)
        self.elite_name = e["name"]

    def boss_alive(self):
        kinds = ("nest", "split") if self.hunt == "nest" else (self.hunt,)
        return any(m.kind in kinds and not m.dead for m in self.monsters)

    def boss_bar(self):
        #HUD 보스 체력바에 넣을 (이름, 체력, 최대 체력). 보스가 없으면 무리, 둘 다 없으면 None
        for m in self.monsters:
            if m.is_boss and not m.dead and m.mode != "emerge":
                extra = " (광폭화)" if m.kind == "iron" and m.rage else ""
                return m.d["name"] + extra, max(0, round(m.hp)), round(m.max_hp)
        alive = [m for m in self.elite_members if not m.dead]
        if alive:
            return self.elite_name, max(0, round(sum(m.hp for m in alive))), round(self.elite_max_hp)
        return None

    def edge_point(self, radius):
        #맵 가장자리 무작위 위치
        side = random.randrange(4)
        if side == 0:
            return Vec(random.uniform(radius, S.MAP_W - radius), radius)
        if side == 1:
            return Vec(random.uniform(radius, S.MAP_W - radius), S.MAP_H - radius)
        if side == 2:
            return Vec(radius, random.uniform(radius, S.MAP_H - radius))
        return Vec(S.MAP_W - radius, random.uniform(radius, S.MAP_H - radius))
