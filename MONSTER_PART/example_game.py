# 시험용 뼈대: Player, Wall, Bullet 클래스와 Game (SOLO_MERGED/logic.py의 뼈대를 옮김)
# 팀 게임이 MonsterGame을 어떻게 붙이는지 보여 주는 예시이자 test_monsters.py가 쓰는 게임. 팀 게임에는 복사하지 않음
#ai 시작
from pygame.math import Vector2 as Vec

import config as S
import monsters as M
#ai 끝
from monster_game import MonsterGame


#ai 시작
class Player:
    def __init__(self, hp):
        self.pos = Vec(S.PREVIEW_SPAWN)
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
#ai 끝


class Game(MonsterGame):
    #ai 시작
    def __init__(self, player_hp=None, stage=1):
        if player_hp is None:
            player_hp = S.CHARACTERS[S.DEFAULT_CHARACTER]["hp"]
    #ai 끝
        #팀 게임이 가진 것: 플레이어, 거점, 구조물, 총알, 골드
        #ai 시작
        self.player = Player(player_hp)
        self.core_pos = Vec(S.BASE_CENTER)
        self.core_hp = S.CORE_HP
        self.walls = []
        self.bullets = []
        self.gold = S.START_GOLD
        self.god = False #시험용: True면 플레이어·거점이 피해를 받지 않음
        #ai 끝
        #몬스터 파트 준비
        self.init_monsters(stage)

    # ---------- 몬스터가 부르는 함수 (팀 게임이 만들어 둬야 함) ----------
    def hurt_player(self, amount):
        if not self.god:
            self.player.hp = max(0, self.player.hp - amount)

    def push_player(self, v):
        #넉백·몸 밀림: 벽·맵 밖으로는 밀리지 않음 (팀 게임은 맵 장애물 판정도 여기서)
        new = self.player.pos + v
        M.clamp_to_map(new, self.player.radius)
        if M.wall_at(self, new, self.player.radius) is None:
            self.player.pos.update(new)

    def hurt_core(self, amount):
        if not self.god:
            self.core_hp = max(0, self.core_hp - amount)

    #ai 시작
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
        #aim: 조준 방향, shooting: 사격 버튼을 누르고 있는지 (플레이어 이동은 팀 코드가 먼저 함)
        if self.phase in ("win", "lose"):
    #ai 끝
            self.update_monsters(dt) #효과·알림 시간만 흐름
            #ai 시작
            return
        p = self.player
        if aim.length_squared() > 0:
            p.aim = aim.normalize()
        p.fire_t -= dt
        if shooting and p.fire_t <= 0:
            p.fire_t = 1 / S.FIRE_RATE
            self.bullets.append(Bullet(p.pos + p.aim * (p.radius + S.BULLET_RADIUS), p.aim))
            #ai 끝

        self.update_monsters(dt) #1) 웨이브·몬스터·몸 충돌

        for b in self.bullets: #2) 총알 -> 몬스터
            #ai 시작
            b.pos += b.vel * dt
            if M.out_of_map(b.pos, 0):
                b.alive = False
                continue
            #ai 끝
            if self.hit_monsters(b.pos, S.BULLET_RADIUS, b.damage, b.vel):
                b.alive = False
        #ai 시작
        self.bullets = [b for b in self.bullets if b.alive]
        #ai 끝

        self.gold += self.collect_rewards() #3) 죽은 몬스터 정리 + 골드
        #ai 시작
        self.walls = [w for w in self.walls if w.hp > 0]

        if self.core_hp <= 0 or p.hp <= 0:
            self.phase = "lose"
        #ai 끝
