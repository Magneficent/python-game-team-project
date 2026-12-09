# [작성: AI(Claude)] 시험용 뼈대: Player, Wall, Bullet 클래스와 Game의 __init__(웨이브 상태 제외)·say·build_wall·update
# 몬스터 시험용 '뼈대' Game (팀원 logic.py가 오기 전까지 몬스터를 돌려 보려고 만든 최소한의 규칙)
# 팀원 logic.py와 합칠 때: 이 파일은 버리고, 아래 '[몬스터 연결]' 표시한 곳만 팀원 Game에 옮긴다.
# TEAM_PROMPT 규칙: pygame 화면·소리를 모름 (Vector2만 씀). 그래서 화면 없이 시험할 수 있다.
import random

from pygame.math import Vector2 as Vec

import config as C
import monsters as M


class Player:
    def __init__(self):
        self.pos = Vec(C.WIDTH / 2, C.HEIGHT / 2 + 90)
        self.radius = C.PLAYER_RADIUS
        self.hp = self.max_hp = C.PLAYER_HP
        self.aim = Vec(1, 0)
        self.fire_t = 0.0


class Wall:
    def __init__(self, pos):
        self.pos = Vec(pos)
        self.hp = C.WALL_HP


class Bullet:
    def __init__(self, pos, direction):
        self.pos = Vec(pos)
        self.vel = direction * C.BULLET_SPEED
        self.damage = C.BULLET_DAMAGE
        self.alive = True


class Game:
    def __init__(self):
        self.player = Player()
        self.base_pos = Vec(C.WIDTH / 2, C.HEIGHT / 2)
        self.base_hp = C.BASE_HP
        self.walls = []
        self.bullets = []
        self.monsters = []
        self.effects = [] #[몬스터 연결] 그리기용 효과 (폭발, 사망 모션, 구덩이 등). main.py가 그림
        self.events = [] #소리 이름 (main.py가 꺼내 재생하고 비움)
        self.notice, self.notice_t = "", 0.0
        self.gold = 50
        self.phase = "break" #break(쉬는 시간) / wave / win / lose
        self.god = False #시험용: True면 플레이어·거점이 피해를 받지 않음
        #웨이브 상태
        self.wave = 0
        self.timer = C.FIRST_BREAK #쉬는 시간 남은 초
        self.wave_t = 0.0 #웨이브 시작 뒤 지난 시간
        self.queue = [] #아직 안 나온 일반 몬스터 종류
        self.spawn_t = 0.0
        self.warns = [] #예고 중인 보스·무리: {"what", "kind", "pos", "t"(남은 초)}
        self.elite_warned = self.boss_warned = False
        self.hunt = None #토벌 중인 보스 kind ('iron' / 'nest')
        self.elite_members, self.elite_max_hp, self.elite_name = [], 0, ""

    def say(self, text, sound=None):
        self.notice, self.notice_t = text, 2.5
        if sound:
            self.events.append(sound)

    # ---------- 몬스터가 부르는 함수 [몬스터 연결] (팀원 Game에도 같은 이름으로 필요) ----------
    def hurt_player(self, amount):
        if not self.god:
            self.player.hp -= amount

    def push_player(self, v):
        #넉백: 벽·화면 밖으로는 밀리지 않음
        new = self.player.pos + v
        M.clamp_to_map(new, self.player.radius)
        if M.wall_at(self, new, self.player.radius) is None:
            self.player.pos = new

    def hurt_base(self, amount):
        if not self.god:
            self.base_hp = max(0, self.base_hp - amount)

    def add_effect(self, name, pos, **extra):
        e = {"name": name, "pos": Vec(pos), "t": 0.0, "dur": C.EFFECT_TIME.get(name, 0.6)}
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
        return self.base_pos + Vec(C.NEST["start_radius"], 0).rotate(angle)

    # ---------- 벽 (시험용) ----------
    def build_wall(self, pos):
        x = int(pos[0] // C.TILE) * C.TILE + C.TILE / 2 #40px 칸 가운데
        y = int(pos[1] // C.TILE) * C.TILE + C.TILE / 2
        p = Vec(x, y)
        if M.touching(p, C.WALL_RADIUS, self.base_pos, C.BASE_RADIUS):
            return False
        if any(w.pos == p for w in self.walls):
            return False
        self.walls.append(Wall(p))
        return True

    # ---------- 한 프레임 ----------
    def update(self, dt, move, aim, shooting):
        self.notice_t = max(0.0, self.notice_t - dt)
        for e in self.effects:
            e["t"] += dt
        self.effects = [e for e in self.effects if e["t"] < e["dur"]]
        if self.phase in ("win", "lose"):
            return

        p = self.player
        if move.length_squared() > 0: #이동 (벽에 막히면 멈춤)
            new = p.pos + move.normalize() * C.PLAYER_SPEED * dt
            M.clamp_to_map(new, p.radius)
            if M.wall_at(self, new, p.radius) is None:
                p.pos = new
        if aim.length_squared() > 0:
            p.aim = aim.normalize()
        p.fire_t -= dt
        if shooting and p.fire_t <= 0:
            p.fire_t = 1 / C.FIRE_RATE
            self.bullets.append(Bullet(p.pos + p.aim * (p.radius + 2), p.aim))
            self.events.append("gun")

        self.update_wave(dt)

        for m in list(self.monsters): #[몬스터 연결] 몬스터가 새 몬스터를 넣을 수 있어서 복사본으로 돎
            if not m.dead:
                m.update(self, dt)

        for b in self.bullets: #[몬스터 연결] 총알 -> 몬스터 (can_hit이 False면 지나감)
            b.pos += b.vel * dt
            if M.out_of_map(b.pos, 0):
                b.alive = False
                continue
            for m in list(self.monsters):
                if not m.dead and m.can_hit() and M.touching(b.pos, C.BULLET_RADIUS, m.pos, m.radius):
                    m.take_damage(self, b.damage, b.vel)
                    b.alive = False
                    break
        self.bullets = [b for b in self.bullets if b.alive]

        for m in self.monsters: #[몬스터 연결] 죽은 몬스터 정리 + 골드
            if m.dead and not m.no_reward:
                self.gold += m.gold
        self.monsters = [m for m in self.monsters if not m.dead]
        self.walls = [w for w in self.walls if w.hp > 0]

        if self.base_hp <= 0 or p.hp <= 0:
            self.phase = "lose"

    # =================================================================
    # 웨이브 진행
    #   웨이브별 몬스터 등장, 1웨이브 '장갑 행렬' 무리, 보스 예고·등장, 토벌 성공 알림
    # =================================================================
    def update_wave(self, dt):
        if self.phase == "break":
            self.timer -= dt
            if self.timer <= 0:
                self.start_wave()
            return
        if self.phase != "wave":
            return
        cfg = C.WAVES[self.wave - 1]
        self.wave_t += dt
        #일반 몬스터: 0.7초마다 한 마리씩 화면 가장자리에서
        self.spawn_t -= dt
        if self.queue and self.spawn_t <= 0:
            self.spawn_t = C.SPAWN_EVERY
            kind = self.queue.pop(0)
            self.spawn_monster(kind, self.edge_point(C.MONSTERS[kind]["radius"]))
        #무리·보스 예고
        if cfg["elite"] and not self.elite_warned and self.wave_t >= C.ELITES[cfg["elite"]]["at"]:
            self.elite_warned = True
            self.warns.append({"what": "elite", "kind": cfg["elite"], "pos": self.edge_point(60), "t": C.WARN_TIME})
            self.say(C.ELITES[cfg["elite"]]["name"] + "이 다가옵니다!", "boss")
        if cfg["boss"] and not self.boss_warned and self.wave_t >= cfg["boss"][1]:
            self.boss_warned = True
            kind = cfg["boss"][0]
            pos = self.nest_start_point(random.uniform(0, 360)) if kind == "nest" else self.edge_point(C.IRON["radius"])
            self.warns.append({"what": "boss", "kind": kind, "pos": pos, "t": C.WARN_TIME})
            self.say(C.BOSS_NAMES[kind] + " 등장 예고!", "boss")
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
            self.say(C.BOSS_NAMES[self.hunt] + " 토벌 성공!", "clear")
            self.hunt = None
        if self.elite_members and all(m.dead for m in self.elite_members):
            self.say(self.elite_name + " 격파!", "clear")
            self.elite_members = []
        #웨이브 끝: 다 나왔고, 예고도 없고, 남은 몬스터도 없음
        if not self.queue and not self.warns and not self.monsters and not self.hunt and not self.elite_members                 and (not cfg["elite"] or self.elite_warned) and (not cfg["boss"] or self.boss_warned):
            if self.wave >= len(C.WAVES):
                self.phase = "win"
                self.say("모든 웨이브 클리어! 승리", "clear")
            else:
                self.phase = "break"
                self.timer = C.BREAK_TIME
                self.say("웨이브 {} 클리어".format(self.wave), "clear")

    def start_wave(self):
        self.wave += 1
        self.phase = "wave"
        self.wave_t = 0.0
        self.spawn_t = 0.0
        self.queue = [k for k, n in C.WAVES[self.wave - 1]["monsters"].items() for _ in range(n)]
        random.shuffle(self.queue)
        self.elite_warned = self.boss_warned = False
        self.say("웨이브 {} 시작".format(self.wave))

    def skip_break(self):
        #N키: 쉬는 시간을 끝내고 바로 다음 웨이브
        if self.phase == "break":
            self.timer = 0

    def spawn_elite(self, name, pos):
        #무리: 예고한 자리에 뭉쳐서 나옴 (각자 자기 규칙대로 움직임)
        kinds = [k for k, n in C.ELITES[name]["members"].items() for _ in range(n)]
        inward = M.toward(pos, self.base_pos)
        side = Vec(-inward.y, inward.x)
        self.elite_members = []
        for i, kind in enumerate(kinds):
            p = pos + side * ((i % 4) - 1.5) * 34 - inward * (i // 4) * 34
            M.clamp_to_map(p, C.MONSTERS[kind]["radius"])
            self.elite_members.append(self.spawn_monster(kind, p))
        self.elite_max_hp = sum(m.max_hp for m in self.elite_members)
        self.elite_name = C.ELITES[name]["name"]

    def boss_alive(self):
        kinds = ("nest", "split") if self.hunt == "nest" else (self.hunt,)
        return any(m.kind in kinds and not m.dead for m in self.monsters)

    def edge_point(self, radius):
        #화면 가장자리 무작위 위치
        side = random.randrange(4)
        if side == 0:
            return Vec(random.uniform(radius, C.WIDTH - radius), radius)
        if side == 1:
            return Vec(random.uniform(radius, C.WIDTH - radius), C.HEIGHT - radius)
        if side == 2:
            return Vec(radius, random.uniform(radius, C.HEIGHT - radius))
        return Vec(C.WIDTH - radius, random.uniform(radius, C.HEIGHT - radius))
