# [작성: AI(Claude)] 도우미 함수, IronCrusher, ToxicNest (일반 몬스터 6종 Monster 클래스는 제외) (기획·설계 결정·검수: 몬스터 파트 담당)
# 솔로 버전 몬스터 행동 (일반 6종, 철갑 파쇄자, 독성 둥지·분열체)
# TEAM_PROMPT 규칙: pygame 화면·소리를 모름 (Vector2만 씀), 숫자는 config, 충돌은 원끼리만, 클래스 상속 없음
#
# 이 파일이 Game(logic.py)에서 쓰는 것 (팀원 Game에도 같은 이름이 있어야 함):
#   game.player.pos / game.player.radius, game.base_pos, game.walls (각 벽 .pos .hp), game.monsters
#   game.hurt_player(피해), game.push_player(밀 벡터), game.hurt_base(피해)
#   game.add_effect(이름, 위치, ...)  - 그리기용 효과 (폭발, 사망 모션 등)
#   game.events                      - 소리 이름 ("explosion" 등)
#
# Game이 할 일:
#   매 프레임 각 몬스터의 update(game, dt)를 부름 (몬스터를 새로 넣을 수 있으니 list(game.monsters)로 돌 것)
#   총알이 닿으면: m.can_hit()가 True일 때만 m.take_damage(game, 피해, 총알 속도)  (False면 총알이 지나감)
#   m.dead가 True면 목록에서 빼고, m.no_reward가 False면 m.gold만큼 골드를 줌
import math
import random

from pygame.math import Vector2 as Vec

import config as C


# =====================================================================
# 도우미 함수
# =====================================================================
def touching(pos1, r1, pos2, r2):
    #두 원이 닿았는지 (팀원 logic.touching과 같은 규칙)
    return pos1.distance_to(pos2) <= r1 + r2


def gap(pos1, r1, pos2, r2):
    #두 원의 가장자리 사이 거리 (닿아 있으면 0 이하)
    return pos1.distance_to(pos2) - r1 - r2


def toward(a, b):
    #a에서 b로 가는 길이 1짜리 방향 (같은 자리면 0)
    d = Vec(b) - a
    return d.normalize() if d.length_squared() > 0 else Vec(0, 0)


def wall_at(game, pos, radius):
    #pos에 놓인 원(radius)과 닿는 벽 하나 (없으면 None)
    for w in game.walls:
        if w.hp > 0 and touching(pos, radius, w.pos, C.WALL_RADIUS):
            return w
    return None


def out_of_map(pos, radius):
    return (pos.x < radius or pos.y < radius
            or pos.x > C.WIDTH - radius or pos.y > C.HEIGHT - radius)


def clamp_to_map(pos, radius):
    pos.x = min(max(pos.x, radius), C.WIDTH - radius)
    pos.y = min(max(pos.y, radius), C.HEIGHT - radius)


def explode(game, pos, radius, f, effect):
    #폭발: 반경 안의 플레이어·몬스터·벽에 피해 (자폭병이 자폭병을 죽이면 연쇄 폭발)
    game.add_effect(effect, Vec(pos), radius=radius)
    game.events.append("explosion")
    if touching(pos, radius, game.player.pos, game.player.radius):
        game.hurt_player(f["player_damage"])
    for m in list(game.monsters):
        if not m.dead and m.can_hit() and touching(pos, radius, m.pos, m.radius):
            m.take_damage(game, f["monster_damage"], m.pos - pos) #방향 = 폭발 중심에서 몬스터 쪽
    for w in game.walls:
        if touching(pos, radius, w.pos, C.WALL_RADIUS):
            w.hp -= f["wall_damage"]


def spawn_around(game, kind, center, count, dist):
    #center 둘레에 일반 몬스터 count마리 (수송병·둥지 소환용). 만든 몬스터 리스트를 돌려줌
    made = []
    for i in range(count):
        a = 360 * i / count + random.uniform(-15, 15)
        p = center + Vec(dist, 0).rotate(a)
        clamp_to_map(p, C.MONSTERS[kind]["radius"])
        m = Monster(kind, p)
        game.monsters.append(m)
        made.append(m)
    return made


def angle_between(a, b):
    #두 방향 사이 각도(도, 0~180)
    if a.length_squared() == 0 or b.length_squared() == 0:
        return 0
    return abs((a.angle_to(b) + 180) % 360 - 180)


# =====================================================================
# 일반 몬스터 6종 (종류별 차이는 config.MONSTERS 표의 값으로만 나눔)
# =====================================================================
class Monster:
    is_boss = False

    def __init__(self, kind, pos):
        d = C.MONSTERS[kind]
        self.kind = kind
        self.d = d
        self.pos = Vec(pos)
        self.radius = d["radius"]
        self.hp = self.max_hp = d["hp"]
        self.gold = d["gold"]
        self.face = Vec(1, 0) #바라보는 방향 (그리기용)
        self.mode = "move" #move / attack / charge / fuse
        self.mode_t = 0.0 #지금 mode가 된 뒤 지난 시간
        self.age = 0.0
        self.hit_t = 9.0 #마지막으로 맞은 뒤 지난 시간 (그리기: 피격 점멸)
        self.dead = False
        self.no_reward = False #스스로 사라지면(자폭·수송병 도착) 골드 없음
        self.cooldown = 0.0 #돌진 쿨타임
        self.charge_dir = Vec(0, 0)
        self.charge_left = 0.0
        self.lane = None #(시작, 끝) 돌진 경로 (그리기용)
        self.fuse_target = None #벽에 막혀 자폭하면 그 벽 자리

    def set_mode(self, mode):
        if self.mode != mode:
            self.mode = mode
            self.mode_t = 0.0

    def can_hit(self):
        return not self.dead

    def take_damage(self, game, amount, from_dir=None):
        if self.dead:
            return
        self.hp -= amount
        self.hit_t = 0.0
        if self.hp <= 0:
            self.die(game, reward=True)

    def die(self, game, reward):
        #죽음 처리. 자폭병은 그 자리에서 폭발, 수송병은 돌격병을 낳음
        self.dead = True
        self.no_reward = not reward
        if "fuse" in self.d:
            explode(game, self.pos, self.d["fuse"]["radius"], self.d["fuse"], "explosion")
            return #폭발 효과가 사망 모션 대신
        if "arrive" in self.d:
            a = self.d["arrive"]
            spawn_around(game, a["spawn"], self.pos, a["count"], self.radius + 14)
        game.add_effect("death", Vec(self.pos), kind=self.kind, face=Vec(self.face))
        game.events.append("monster")

    # ---------- 갱신 ----------
    def update(self, game, dt):
        self.age += dt
        self.mode_t += dt
        self.hit_t += dt
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.mode == "fuse":
            self.update_fuse(game, dt)
            return
        if self.mode == "charge":
            self.update_charge(game, dt)
            return

        if self.d["target"] == "player":
            goal, goal_r = game.player.pos, game.player.radius
        else:
            goal, goal_r = game.base_pos, C.BASE_RADIUS
        g = gap(self.pos, self.radius, goal, goal_r)
        self.face = toward(self.pos, goal) or self.face

        #돌파병: 가까우면 돌진 시작
        if "charge" in self.d and self.cooldown <= 0 and g <= self.d["charge"]["start"]:
            self.start_charge(goal)
            return
        #자폭병: 가까우면 퓨즈 시작
        if "fuse" in self.d and g <= self.d["fuse"]["start"]:
            self.set_mode("fuse")
            return

        if g <= 0: #목표에 닿음
            if "arrive" in self.d: #수송병: 거점에 큰 피해를 주고 사라짐
                game.hurt_base(self.d["arrive"]["base_damage"])
                self.die(game, reward=False)
                return
            self.set_mode("attack")
            if self.d["target"] == "player":
                game.hurt_player(self.d["dps"] * dt)
            else:
                game.hurt_base(self.d["dps"] * dt)
            return

        wall = self.step(game, goal, self.d["speed"] * C.MONSTER_SPEED_MUL * dt)
        if wall is not None: #벽에 막힘
            if "arrive" in self.d:
                wall.hp -= self.d["arrive"]["wall_damage"]
                self.die(game, reward=False)
            elif "fuse" in self.d:
                self.fuse_target = Vec(wall.pos)
                self.set_mode("fuse")
            else:
                self.set_mode("attack")
                self.face = toward(self.pos, wall.pos) or self.face
                wall.hp -= self.d["dps"] * dt
        else:
            self.set_mode("move")

    def step(self, game, goal, dist):
        #goal 쪽으로 dist만큼. 벽에 닿으면 움직이지 않고 그 벽을 돌려줌
        d = toward(self.pos, goal)
        new = self.pos + d * dist
        wall = wall_at(game, new, self.radius)
        if wall is not None:
            return wall
        self.pos = new
        return None

    # ---------- 돌파병 돌진 ----------
    def start_charge(self, goal):
        c = self.d["charge"]
        self.charge_dir = toward(self.pos, goal) or Vec(self.face)
        self.charge_left = c["dist"]
        self.lane = (Vec(self.pos), self.pos + self.charge_dir * c["dist"])
        self.face = Vec(self.charge_dir)
        self.set_mode("charge")

    def update_charge(self, game, dt):
        c = self.d["charge"]
        move = min(c["speed"] * dt, self.charge_left)
        new = self.pos + self.charge_dir * move
        self.charge_left -= move
        if touching(new, self.radius, game.player.pos, game.player.radius):
            game.hurt_player(c["damage"])
            game.push_player(self.charge_dir * c["push"])
            self.end_charge()
            return
        wall = wall_at(game, new, self.radius)
        if wall is not None:
            wall.hp -= c["damage"]
            self.end_charge()
            return
        if touching(new, self.radius, game.base_pos, C.BASE_RADIUS):
            game.hurt_base(c["damage"])
            self.end_charge()
            return
        if out_of_map(new, self.radius):
            self.end_charge()
            return
        self.pos = new
        if self.charge_left <= 0:
            self.end_charge()

    def end_charge(self):
        self.cooldown = self.d["charge"]["cooldown"]
        self.lane = None
        self.set_mode("move")

    # ---------- 자폭병 퓨즈 ----------
    def update_fuse(self, game, dt):
        f = self.d["fuse"]
        if self.fuse_target is None: #플레이어를 절반 속도로 쫓아감 (벽 앞에서 자폭이면 제자리)
            self.face = toward(self.pos, game.player.pos) or self.face
            if gap(self.pos, self.radius, game.player.pos, game.player.radius) > 0:
                self.step(game, game.player.pos, self.d["speed"] * C.MONSTER_SPEED_MUL * f["slow"] * dt)
        if self.mode_t >= f["time"]:
            self.die(game, reward=False)


# =====================================================================
# 철갑 파쇄자
# =====================================================================
class IronCrusher:
    is_boss = True
    kind = "iron"

    def __init__(self, pos):
        b = C.IRON
        self.d = b
        self.pos = Vec(pos)
        self.radius = b["radius"]
        self.hp = self.max_hp = b["hp"]
        self.gold = b["gold"]
        self.face = Vec(1, 0)
        self.mode = "move" #move / attack / warn(돌진 예고) / charge / stun
        self.mode_t = 0.0
        self.age = 0.0
        self.hit_t = 9.0
        self.dead = False
        self.no_reward = False
        self.plates = b["plates"]
        self.front_sum = 0.0 #정면으로 받은 피해 누적 (장갑판 깨짐용)
        self.rage = False
        self.cooldown = 0.0
        self.chase = False #True = 플레이어를 쫓는 중, False = 거점으로
        self.goal_is_player = False #돌진 예고 중 대상 (예고 중에는 바뀌지 않음)
        self.aim = Vec(1, 0)
        self.charge_left = 0.0
        self.stun_time = 0.0
        self.lane = None #(시작, 끝) 돌진 경로 (그리기용)

    def set_mode(self, mode):
        if self.mode != mode:
            self.mode = mode
            self.mode_t = 0.0

    def can_hit(self):
        return not self.dead

    def warn_time(self):
        return self.d["rage_warn"] if self.rage else self.d["warn"]

    # ---------- 피해 (방향별 장갑) ----------
    def take_damage(self, game, amount, from_dir=None):
        if self.dead:
            return
        mul = 1.0
        if not self.rage and self.mode != "stun" and from_dir is not None and from_dir.length_squared() > 0:
            hit_from = -Vec(from_dir) #맞은 쪽 = 공격이 날아온 반대 방향
            a = angle_between(self.face, hit_from)
            if a <= 45: #정면
                mul = self.d["front_mul"][self.plates]
                self.front_sum += amount
                if self.front_sum >= self.d["plate_break"]:
                    self.break_plate(game)
            elif a < 135: #측면
                mul = self.d["side_mul"]
        self.hp -= amount * mul
        self.hit_t = 0.0
        if self.hp <= 0:
            self.dead = True
            game.add_effect("boss_death", Vec(self.pos), kind="iron", face=Vec(self.face),
                            plates=self.plates, rage=self.rage)
            game.events.append("explosion")

    def break_plate(self, game):
        if self.plates <= 0:
            return
        self.plates -= 1
        self.front_sum = 0.0
        game.add_effect("plate_break", self.pos + self.face * self.radius)
        if self.plates == 0: #광폭화
            self.rage = True
            game.events.append("boss")

    # ---------- 갱신 ----------
    def update(self, game, dt):
        self.age += dt
        self.mode_t += dt
        self.hit_t += dt
        if self.mode == "stun":
            if self.mode_t >= self.stun_time:
                self.set_mode("move")
            return
        if self.mode == "warn":
            self.update_warn(game)
            return
        if self.mode == "charge":
            self.update_charge(game, dt)
            return
        self.cooldown = max(0.0, self.cooldown - dt)

        p = game.player
        pg = gap(self.pos, self.radius, p.pos, p.radius)
        if self.chase and pg > self.d["lose"]:
            self.chase = False #놓침 -> 거점으로
        if not self.chase and pg <= self.d["detect"]:
            self.chase = True
        if self.chase:
            goal, goal_r = p.pos, p.radius
        else:
            goal, goal_r = game.base_pos, C.BASE_RADIUS
        g = gap(self.pos, self.radius, goal, goal_r)
        self.face = toward(self.pos, goal) or self.face

        if self.cooldown <= 0 and g <= self.d["charge_start"]: #멈추고 돌진 예고
            self.goal_is_player = self.chase
            self.aim = Vec(self.face)
            self.set_mode("warn")
            self.update_warn(game)
            return
        if g <= 0: #닿아서 근접 공격
            self.set_mode("attack")
            if self.chase:
                game.hurt_player(self.d["dps"] * dt)
            else:
                game.hurt_base(self.d["dps"] * dt)
            return
        speed = (self.d["rage_speed"] if self.rage else self.d["speed"]) * C.MONSTER_SPEED_MUL
        new = self.pos + self.face * speed * dt
        wall = wall_at(game, new, self.radius)
        if wall is not None: #걷다가 막히면 벽을 때림 (돌진과 다르게 바로 부수지 않음)
            self.set_mode("attack")
            wall.hp -= self.d["dps"] * dt
            return
        self.pos = new
        self.set_mode("move")

    def update_warn(self, game):
        #예고: 대상을 조준하다가 마지막 lock초는 방향 고정. 바닥에 경로 표시
        goal = game.player.pos if self.goal_is_player else game.base_pos
        if self.mode_t < self.warn_time() - self.d["lock"]:
            self.aim = toward(self.pos, goal) or self.aim
        self.face = Vec(self.aim)
        self.lane = (Vec(self.pos), self.pos + self.aim * self.d["charge_dist"])
        if self.mode_t >= self.warn_time():
            self.charge_left = self.d["charge_dist"]
            self.set_mode("charge")

    def update_charge(self, game, dt):
        b = self.d
        move = min(b["charge_speed"] * dt, self.charge_left)
        new = self.pos + self.aim * move
        self.charge_left -= move
        if touching(new, self.radius, game.player.pos, game.player.radius):
            game.hurt_player(b["charge_damage"])
            game.push_player(self.aim * b["push"])
            self.end_charge()
            return
        wall = wall_at(game, new, self.radius)
        if wall is not None: #벽을 부수고 기절 + 장갑판 1장 깨짐 (핵심 공략)
            wall.hp = 0
            self.break_plate(game)
            self.stun(b["stun_wall_rage"] if self.rage else b["stun_wall"])
            game.events.append("explosion")
            return
        if touching(new, self.radius, game.base_pos, C.BASE_RADIUS): #거점 돌진: 큰 피해 + 기절
            game.hurt_base(b["base_damage"])
            self.stun(b["stun_base"])
            return
        if out_of_map(new, self.radius): #맵 끝: 기절만
            clamp_to_map(new, self.radius)
            self.pos = new
            self.stun(b["stun_edge"])
            return
        self.pos = new
        if self.charge_left <= 0:
            self.end_charge()

    def end_charge(self):
        self.cooldown = self.d["rage_cooldown"] if self.rage else self.d["cooldown"]
        self.lane = None
        self.set_mode("move")

    def stun(self, seconds):
        self.end_charge()
        self.stun_time = seconds
        self.set_mode("stun")


# =====================================================================
# 독성 둥지 + 둥지 분열체 (한 클래스, kind로 나눔: 'nest' / 'split')
# =====================================================================
class ToxicNest:
    is_boss = True

    def __init__(self, game, pos, split_name=None, hp=None, acid_delay=0.0):
        self.kind = "split" if split_name else "nest"
        self.split_name = split_name #'alpha' / 'beta' (그리기용)
        d = C.SPLIT if split_name else C.NEST
        self.d = d
        self.pos = Vec(pos)
        self.radius = d["radius"]
        self.hp = self.max_hp = hp if hp is not None else d["hp"]
        self.gold = d["gold"]
        self.face = Vec(1, 0)
        self.age = 0.0
        self.hit_t = 9.0
        self.dead = False
        self.no_reward = False
        #nest: emerge(솟아오름) / move / stagger(벽 부순 뒤 멈춤)
        #split: spawn(나타남) / move / fuse(죽은 뒤 자폭 대기, 무적)
        self.mode = "spawn" if split_name else "emerge"
        self.mode_t = 0.0
        #산성 분출
        self.acid_cd = d["acid_cooldown"] + acid_delay
        self.acid_warn = None #예고 중이면 지난 시간, 아니면 None
        self.acid_dir = Vec(1, 0)
        self.acid_fire_t = 9.0 #분출한 뒤 지난 시간 (그리기: 분출 모션)
        #나선 배회 (둥지만)
        off = self.pos - game.base_pos
        self.orbit_r = off.length()
        self.orbit_a = math.degrees(math.atan2(off.y, off.x))
        self.summon_t = 0.0
        self.summon_fx_t = 9.0 #소환한 뒤 지난 시간 (그리기)
        self.summons = []

    def set_mode(self, mode):
        if self.mode != mode:
            self.mode = mode
            self.mode_t = 0.0

    def can_hit(self):
        #등장 중(둥지)·퓨즈 중(분열체)에는 맞지 않음 (총알이 지나감)
        return not self.dead and self.mode not in ("emerge", "fuse")

    def take_damage(self, game, amount, from_dir=None):
        if not self.can_hit():
            return
        self.hp -= amount
        self.hit_t = 0.0
        if self.hp > 0:
            return
        if self.kind == "split": #바로 죽지 않고 퓨즈 시작
            self.hp = 0
            self.acid_warn = None
            self.set_mode("fuse")
            return
        self.dead = True #둥지: 좌우로 분열체 2개
        game.add_effect("boss_death", Vec(self.pos), kind="nest", face=Vec(self.face))
        side = Vec(-self.face.y, self.face.x) or Vec(1, 0)
        hp = self.max_hp * C.SPLIT["hp_ratio"]
        for i, name in enumerate(("alpha", "beta")):
            p = self.pos + side * (self.radius * (1 if i == 0 else -1))
            clamp_to_map(p, C.SPLIT["radius"])
            game.monsters.append(ToxicNest(game, p, name, hp, C.SPLIT["acid_offset"] * i))
        game.events.append("boss")

    # ---------- 갱신 ----------
    def update(self, game, dt):
        self.age += dt
        self.mode_t += dt
        self.hit_t += dt
        self.acid_fire_t += dt
        self.summon_fx_t += dt
        if self.kind == "nest":
            self.update_nest(game, dt)
        else:
            self.update_split(game, dt)

    def update_nest(self, game, dt):
        if self.mode == "emerge":
            if self.mode_t >= self.d["emerge"]:
                game.add_effect("crater", Vec(self.pos))
                self.set_mode("move")
            return
        if self.mode == "stagger":
            if self.mode_t >= self.d["stagger"]:
                self.set_mode("move")
            return
        self.update_acid(game, dt)
        #자폭병 소환
        self.summon_t += dt
        if self.summon_t >= self.d["summon_every"]:
            self.summon_t = 0.0
            self.summons = [m for m in self.summons if not m.dead]
            if len(self.summons) <= self.d["summon_cap"] - self.d["summon_count"]:
                made = spawn_around(game, self.d["summon_kind"], self.pos, self.d["summon_count"], self.radius + 16)
                for m in made:
                    m.gold = 0 #소환된 자폭병은 골드 없음 (소환 반복으로 골드를 쌓지 못하게)
                self.summons += made
                self.summon_fx_t = 0.0
        #나선 배회: 거점 둘레를 시계 방향으로 돌면서 반경이 줄어듦
        self.orbit_a += math.degrees(self.d["orbit_speed"] * dt / max(self.orbit_r, 1))
        self.orbit_r -= self.d["shrink"] * dt
        new = game.base_pos + Vec(self.orbit_r, 0).rotate(self.orbit_a)
        self.face = toward(self.pos, new) or self.face
        wall = wall_at(game, new, self.radius)
        if wall is not None: #나선 위의 벽은 닿자마자 부수고 잠깐 멈춤
            wall.hp = 0
            self.set_mode("stagger")
        self.pos = new
        if touching(self.pos, self.radius, game.base_pos, C.BASE_RADIUS): #거점 도달 = 패배
            game.hurt_base(game.base_hp)

    def update_split(self, game, dt):
        p = game.player
        if self.mode == "spawn":
            if self.mode_t >= self.d["spawn_time"]:
                self.set_mode("move")
            return
        speed = self.d["speed"] * C.MONSTER_SPEED_MUL
        if self.mode == "fuse":
            speed *= self.d["fuse"]["slow"]
            if self.mode_t >= self.d["fuse"]["time"]:
                self.dead = True
                explode(game, self.pos, self.d["fuse"]["radius"], self.d["fuse"], "split_explosion")
                return
        else:
            self.update_acid(game, dt)
        self.face = toward(self.pos, p.pos) or self.face
        if gap(self.pos, self.radius, p.pos, p.radius) > 0:
            new = self.pos + self.face * speed * dt
            if wall_at(game, new, self.radius) is None:
                self.pos = new

    # ---------- 산성 분출 ----------
    def update_acid(self, game, dt):
        a = C.ACID
        p = game.player
        if self.acid_warn is None:
            self.acid_cd -= dt
            if self.acid_cd > 0 or gap(self.pos, self.radius, p.pos, p.radius) > a["reach"]:
                return
            if self.kind == "split" and self.other_split_warning(game):
                return #솔로: 다른 분열체가 예고 중이면 기다림
            self.acid_warn = 0.0
        self.acid_warn += dt
        if self.acid_warn < a["warn"] - a["lock"]: #마지막 lock초 전까지는 플레이어를 조준
            self.acid_dir = toward(self.pos, p.pos) or self.acid_dir
        if self.acid_warn >= a["warn"]: #분출
            to_p = p.pos - self.pos
            if (gap(self.pos, self.radius, p.pos, p.radius) <= a["reach"]
                    and angle_between(self.acid_dir, to_p) <= a["arc"] / 2):
                game.hurt_player(a["damage"])
            game.events.append("acid")
            self.acid_warn = None
            self.acid_cd = self.d["acid_cooldown"]
            self.acid_fire_t = 0.0

    def other_split_warning(self, game):
        for m in game.monsters:
            if m is not self and getattr(m, "kind", "") == "split" and not m.dead and m.acid_warn is not None:
                return True
        return False
