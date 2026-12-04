"""
게임 실행 - 맵(거점/구조물) / 이펙트 / 게임 루프

[몬스터 파트가 아닌 부분 - 테스트·상속용 임시 구현]
몬스터(좀비)를 시험하려고 만든 테스트 화면이다. 거점·구조물·플레이어·게임 루프는 각 담당이
구현하기 전까지 임시로 넣은 것이고, 몬스터 로직은 monster.py에 있다.
  [임시-거점] / [임시-구조물] / [임시-플레이어] / [임시-맵] 태그로 표시 (찾기: grep -rnF "[임시-" .)

조작
  WASD : 이동            좌클릭(누르고 있기) : 사격
  우클릭 : 구조물 설치 / 제거
           (몬스터는 구조물에 막히면 구조물을 공격해서 부숨. 저격형 궤적도 막음)
  1~6  : 거점 공격 몬스터 소환 (근거리 기본, 장갑, 수송, 원거리 기본, 포격, 저격)
  7 8 9 0 - = : 플레이어 공격 몬스터 소환 (근거리 기본, 자폭, 돌파, 원거리 기본, 기관총, 장판)
  B : 보스(강화 수송형) 소환     N : 보스(독성 둥지) 소환     V : 보스(철갑 파쇄자) 소환
  Space : 무작위 소환(보스 제외)   Q : 전체 기절(2초) 테스트   E : 전체 넉백 테스트
  G : 사거리 표시       M : 솔로 모드(이후 소환되는 보스에 적용)
  R : 재시작            Esc : 종료

python main.py --stats  -> 모든 몬스터 스탯을 표로 출력
"""
import random
import sys

import pygame

from common import (Vec, TILE, HUD_H, W, H, FIELD, FPS,
                    WHITE, BLACK, GREY, RED, ORANGE, YELLOW, PURPLE, BG, GRID,
                    calc_damage, circle_hits_rect, clamp, fmt, tiles)
from player import Player, PLAYER_HP
from monster import (MeleeBaseBasic, Armored, Transport, RangedBaseBasic, Artillery, Sniper,
                     MeleePlayerBasic, Suicide, Breaker, RangedPlayerBasic, MachineGun,
                     PuddleThrower, TransportBoss, ToxicNest, IronCrusher, MONSTER_TYPES, print_stat_table)

# =====================================================================
# 테스트용 값 (기획서에 없는 부분 - 자유롭게 조정)
# =====================================================================
BASE_HP, BASE_DEF = 100, 0  # [임시-거점]
STRUCT_HP, STRUCT_DEF = 10, 0  # [임시-구조물]

# 소환 키 배치
SPAWN_KEYS = [
    (pygame.K_1, MeleeBaseBasic), (pygame.K_2, Armored), (pygame.K_3, Transport),
    (pygame.K_4, RangedBaseBasic), (pygame.K_5, Artillery), (pygame.K_6, Sniper),
    (pygame.K_7, MeleePlayerBasic), (pygame.K_8, Suicide), (pygame.K_9, Breaker),
    (pygame.K_0, RangedPlayerBasic), (pygame.K_MINUS, MachineGun), (pygame.K_EQUALS, PuddleThrower),
    (pygame.K_b, TransportBoss), (pygame.K_n, ToxicNest), (pygame.K_v, IronCrusher),
]


# =====================================================================
# 1. 월드 오브젝트 (거점 / 구조물)
# =====================================================================
# [임시-거점] 거점 담당 구현 전까지 몬스터 테스트용 (몬스터는 rect / hp / nearest_point만 씀)
class Base:
    def __init__(self):
        self.rect = pygame.Rect(0, 0, tiles(2), tiles(4))
        self.rect.center = FIELD.center          # 거점은 맵 중앙 (실제 게임과 같게)
        self.hp = BASE_HP

    def nearest_point(self, p):
        return Vec(clamp(p.x, self.rect.left, self.rect.right),
                   clamp(p.y, self.rect.top, self.rect.bottom))


# [임시-구조물] 건축 담당 구현 전까지 몬스터 테스트용 (몬스터는 cell / rect / hp만 씀)
class Structure:
    def __init__(self, cell):
        self.cell = cell
        self.rect = pygame.Rect(cell[0] * TILE, FIELD.top + cell[1] * TILE, TILE, TILE)
        self.hp = STRUCT_HP


# =====================================================================
# 2. 장판 / 이펙트
# =====================================================================
class Puddle:
    """장판. 지속시간 / 피해 간격은 PuddleThrower의 특수 수치에서 받아온다"""

    def __init__(self, pos, radius, atk, duration, tick):
        self.pos = Vec(pos)
        self.radius = radius
        self.atk = atk
        self.t_left = duration
        self.tick = tick


class FloatText:
    def __init__(self, pos, text, color):
        self.pos = Vec(pos)
        self.text = text
        self.color = color
        self.t = 0.8


class Ring:
    def __init__(self, pos, radius, color, t=0.35):
        self.pos = Vec(pos)
        self.radius = radius
        self.color = color
        self.t = self.t0 = t


class Tracer:
    def __init__(self, a, b, color):
        self.a, self.b = Vec(a), Vec(b)
        self.color = color
        self.t = 0.15


# =====================================================================
# 3. 게임
# =====================================================================
class Game:
    def __init__(self, font, small_font):
        self.font = font
        self.small = small_font
        self.show_range = False
        self.solo = False                # 솔로 모드 (M): 이후 소환되는 보스에 적용
        self.reset()

    def reset(self):
        self.base = Base()
        self.player = Player()
        self.structures = {}
        self.monsters = []
        self.projectiles = []
        self.shells = []
        self.puddles = []
        self.effects = []
        self.pending_spawns = []
        self.pending_explosions = []
        self.over = None

    # ---------- 소환 ----------
    def spawn(self, cls, pos=None):
        if pos is None:
            margin = tiles(getattr(cls, "HALF_TILES", 1))
            pos = (FIELD.right - margin, random.uniform(FIELD.top + margin, FIELD.bottom - margin))
        m = cls(self, pos)
        self.monsters.append(m)
        return m

    # ---------- 피해 ----------
    def text(self, pos, s, color):
        self.effects.append(FloatText(pos, s, color))

    # [임시-거점]
    def hit_base(self, atk, pos):
        dmg = calc_damage(atk, BASE_DEF)
        self.base.hp -= dmg
        self.text(pos, f"-{fmt(dmg)}", ORANGE)

    # [임시-구조물]
    def blocking_structure(self, pos, radius):
        """반지름 radius인 원이 pos에 있을 때 겹치는 구조물 (없으면 None)"""
        for s in self.structures.values():
            r = s.rect
            near = Vec(clamp(pos.x, r.left, r.right), clamp(pos.y, r.top, r.bottom))
            if pos.distance_to(near) < radius - 1e-6:
                return s
        return None

    def push_out_of_structures(self):
        """넉백 / 밀어내기 등으로 구조물 안에 들어간 몬스터를 밖으로 빼냄"""
        for m in self.monsters:
            if m.dying or m.remove or m.HEAVY:
                continue
            for s in self.structures.values():
                r = s.rect
                near = Vec(clamp(m.pos.x, r.left, r.right), clamp(m.pos.y, r.top, r.bottom))
                d = m.pos - near
                dist = d.length()
                if dist >= m.radius:
                    continue
                if dist > 1e-6:
                    m.pos = near + d / dist * m.radius
                else:                        # 중심이 구조물 안: 가장 가까운 변 밖으로
                    m.pos = min([
                        (m.pos.x - r.left, Vec(r.left - m.radius, m.pos.y)),
                        (r.right - m.pos.x, Vec(r.right + m.radius, m.pos.y)),
                        (m.pos.y - r.top, Vec(m.pos.x, r.top - m.radius)),
                        (r.bottom - m.pos.y, Vec(m.pos.x, r.bottom + m.radius)),
                    ], key=lambda o: o[0])[1]

    # [임시-구조물]
    def hit_structure(self, struct, atk):
        if struct.hp <= 0:
            return
        dmg = calc_damage(atk, STRUCT_DEF)
        struct.hp -= dmg
        self.text(struct.rect.center, f"-{fmt(dmg)}", YELLOW)
        if struct.hp <= 1e-9:
            self.structures.pop(struct.cell, None)

    # [임시-구조물]
    def destroy_structure(self, struct):
        """즉시 파괴 (보스 접촉)"""
        if self.structures.pop(struct.cell, None):
            self.text(struct.rect.center, "파괴!", RED)

    # [임시-거점]
    def base_destroyed_by(self, monster):
        """보스가 거점에 도달: 거점 남은 체력 전부 소실"""
        if self.base.hp > 0:
            self.text(self.base.rect.center, f"-{fmt(self.base.hp)}", ORANGE)
            self.base.hp = 0

    # [임시-플레이어]
    def hit_player(self, atk):
        dmg = calc_damage(atk, self.player.defense)
        self.player.hp -= dmg
        self.text(self.player.pos, f"-{fmt(dmg)}", RED)

    def sniper_shot(self, start, end, atk):
        """궤적 위 거점 앞에 구조물이 있으면 구조물이 대신 맞는다"""
        best, best_d = None, float("inf")
        a = (round(start.x), round(start.y))
        b = (round(end.x), round(end.y))
        for s in self.structures.values():
            clip = s.rect.clipline(a, b)
            if clip:
                d = start.distance_to(clip[0])
                if d < best_d:
                    best, best_d = (s, Vec(clip[0])), d
        if best:
            self.hit_structure(best[0], atk)
            self.effects.append(Tracer(start, best[1], YELLOW))
        else:
            self.hit_base(atk, end)
            self.effects.append(Tracer(start, end, RED))

    def artillery_blast(self, pos, radius, atk):
        """포격형: 거점, 주변 구조물, 플레이어에게 피해 (몬스터는 피해 없음)"""
        self.effects.append(Ring(pos, radius, ORANGE))
        if circle_hits_rect(pos, radius, self.base.rect):
            self.hit_base(atk, pos)
        for s in list(self.structures.values()):
            if circle_hits_rect(pos, radius, s.rect):
                self.hit_structure(s, atk)
        if self.player.pos.distance_to(pos) <= radius + self.player.radius:
            self.hit_player(atk)

    def process_pending(self):
        """자폭 연쇄 폭발 / 수송형 스폰을 순서대로 처리"""
        while self.pending_explosions or self.pending_spawns:
            if self.pending_explosions:
                pos, radius, atk, src, hit_structs = self.pending_explosions.pop(0)
                self.effects.append(Ring(pos, radius, RED))
                if hit_structs:
                    for s in list(self.structures.values()):
                        if circle_hits_rect(pos, radius, s.rect):
                            self.hit_structure(s, atk)
                if self.player.pos.distance_to(pos) <= radius + self.player.radius:
                    self.hit_player(atk)
                for m in list(self.monsters):
                    if m is not src and not m.dying and not m.remove \
                            and m.pos.distance_to(pos) <= radius + m.radius:
                        m.take_damage(atk, pos)     # 폭발 중심 = 피해가 온 방향
            else:
                cls, pos = self.pending_spawns.pop(0)
                self.spawn(cls, pos)

    # ---------- 플레이어 행동 ----------
    # [임시-플레이어]
    def player_shoot(self, mouse):
        if self.over:
            return
        pr = self.player.shoot(mouse)
        if pr:
            self.projectiles.append(pr)

    # [임시-구조물]
    def toggle_structure(self, mouse):
        if not FIELD.collidepoint(mouse):
            return
        cell = (mouse[0] // TILE, (mouse[1] - FIELD.top) // TILE)
        if cell in self.structures:
            del self.structures[cell]
            return
        s = Structure(cell)
        if not s.rect.colliderect(self.base.rect):
            self.structures[cell] = s

    def debug_stun(self):
        for m in self.monsters:
            if not m.dying:
                m.apply_stun(2.0)

    def debug_knockback(self):
        for m in self.monsters:
            if not m.dying:
                m.apply_knockback(m.pos - self.player.pos, 3)

    # ---------- 갱신 ----------
    def update(self, dt, keys):
        for e in self.effects:
            e.t -= dt
            if isinstance(e, FloatText):
                e.pos.y -= 30 * dt
        self.effects = [e for e in self.effects if e.t > 0]
        if self.over:
            return

        self.player.update(dt, keys)
        for m in self.monsters:
            m.update(dt)
        self.separate()
        self.push_out_of_structures()

        for pr in self.projectiles:
            pr.update(dt)
            if pr.dead:
                continue
            if pr.hits == "monster":
                for m in self.monsters:
                    if not m.dying and not m.remove and m.hit_test(pr):
                        m.on_projectile_hit(pr)
                        pr.dead = True
                        break
            elif pr.hits == "player":
                if pr.pos.distance_to(self.player.pos) <= self.player.radius + pr.radius:
                    self.hit_player(pr.atk)
                    pr.dead = True
            elif pr.hits == "structure":
                for s in list(self.structures.values()):
                    if s.rect.collidepoint(pr.pos):
                        self.hit_structure(s, pr.atk)
                        pr.dead = True
                        break
            elif self.base.rect.collidepoint(pr.pos):
                self.hit_base(pr.atk, pr.pos)
                pr.dead = True
        self.projectiles = [p for p in self.projectiles if not p.dead]

        for sh in self.shells:
            sh.update(dt)
            if sh.landed:
                if sh.kind in ("blast", "spore"):
                    self.artillery_blast(sh.target, sh.radius, sh.atk)
                    if sh.kind == "spore":           # 보스 포자탄: 착탄 후 좀비 소환
                        sh.owner.release_spores(sh.target)
                else:
                    o = sh.owner or PuddleThrower
                    self.puddles.append(Puddle(sh.target, sh.radius, sh.atk,
                                               o.PUDDLE_DURATION, o.PUDDLE_TICK))
        self.shells = [s for s in self.shells if not s.landed]

        # 장판: 겹쳐 깔릴 수 있지만 피해는 중첩되지 않음 (몬스터는 피해 없음)
        for pd in self.puddles:
            pd.t_left -= dt
        self.puddles = [p for p in self.puddles if p.t_left > 0]
        inside = [p for p in self.puddles
                  if self.player.pos.distance_to(p.pos) <= p.radius + self.player.radius]
        if inside and self.player.puddle_cd <= 0:
            self.hit_player(max(p.atk for p in inside))
            self.player.puddle_cd = min(p.tick for p in inside)

        self.process_pending()
        self.monsters = [m for m in self.monsters if not m.remove]

        if self.base.hp <= 0:
            self.over = "거점 파괴!  R : 재시작"
        elif self.player.hp <= 0:
            self.over = "플레이어 사망!  R : 재시작"

    def separate(self):
        """몬스터끼리 겹치지 않게 살짝 밀어냄"""
        alive = [m for m in self.monsters
                 if not m.dying and not m.remove and not getattr(m, "charging", False)]
        for i, a in enumerate(alive):
            for b in alive[i + 1:]:
                d = b.pos - a.pos
                dist = d.length()
                overlap = a.radius + b.radius - dist
                if overlap > 0:
                    if dist < 1e-6:
                        d, dist = Vec(1, 0).rotate(random.uniform(0, 360)), 1.0
                    push = d / dist * overlap * 0.5
                    if a.HEAVY and b.HEAVY:
                        continue
                    if a.HEAVY:                      # 보스는 밀리지 않고 상대만 밀어냄
                        b.pos += push * 2
                    elif b.HEAVY:
                        a.pos -= push * 2
                    else:
                        a.pos -= push
                        b.pos += push

    # ---------- 그리기 ----------
    def draw(self, surf):
        surf.fill(BG)
        for x in range(FIELD.left, FIELD.right + 1, TILE):
            pygame.draw.line(surf, GRID, (x, FIELD.top), (x, FIELD.bottom))
        for y in range(FIELD.top, FIELD.bottom + 1, TILE):
            pygame.draw.line(surf, GRID, (FIELD.left, y), (FIELD.right, y))

        for pd in self.puddles:
            s = pygame.Surface((pd.radius * 2, pd.radius * 2), pygame.SRCALPHA)
            alpha = 70 + int(40 * min(pd.t_left, 1.0))
            pygame.draw.circle(s, (*PURPLE, alpha), (pd.radius, pd.radius), pd.radius)
            surf.blit(s, (pd.pos.x - pd.radius, pd.pos.y - pd.radius))

        pygame.draw.rect(surf, (90, 160, 110), self.base.rect, border_radius=6)
        img = self.font.render("거점", True, BLACK)
        surf.blit(img, img.get_rect(center=self.base.rect.center))

        for s in self.structures.values():
            pygame.draw.rect(surf, (150, 120, 80), s.rect.inflate(-4, -4), border_radius=4)
            img = self.small.render(fmt(s.hp), True, WHITE)
            surf.blit(img, img.get_rect(center=s.rect.center))

        for sh in self.shells:
            pygame.draw.circle(surf, ORANGE if sh.kind == "blast" else PURPLE, sh.target, sh.radius, 1)
            pygame.draw.circle(surf, WHITE, sh.draw_pos(), 5)

        for m in self.monsters:
            m.draw(surf, self.small, self.show_range)

        self.player.draw(surf)

        for pr in self.projectiles:
            pygame.draw.circle(surf, pr.color, pr.pos, pr.radius)

        for e in self.effects:
            if isinstance(e, Ring):
                k = e.t / e.t0
                pygame.draw.circle(surf, e.color, e.pos, e.radius * (1.1 - 0.1 * k), max(1, int(4 * k)))
            elif isinstance(e, Tracer):
                pygame.draw.line(surf, e.color, e.a, e.b, 2)
            else:
                img = self.small.render(e.text, True, e.color)
                surf.blit(img, img.get_rect(center=e.pos))

        self.draw_hud(surf)
        if self.over:
            img = self.font.render(self.over, True, WHITE)
            box = img.get_rect(center=FIELD.center).inflate(40, 24)
            pygame.draw.rect(surf, BLACK, box, border_radius=8)
            surf.blit(img, img.get_rect(center=FIELD.center))

    def draw_hud(self, surf):
        pygame.draw.rect(surf, BLACK, (0, 0, W, HUD_H))
        info = (f"거점 HP {fmt(max(self.base.hp, 0))}/{BASE_HP}    "
                f"플레이어 HP {fmt(max(self.player.hp, 0))}/{PLAYER_HP}    "
                f"몬스터 {sum(not m.dying for m in self.monsters)}    "
                f"구조물 {len(self.structures)}    사거리 표시(G) {'ON' if self.show_range else 'OFF'}    "
                f"솔로 모드(M) {'ON' if self.solo else 'OFF'}")
        surf.blit(self.font.render(info, True, WHITE), (10, 6))
        help1 = "거점 공격 1:기본 2:장갑 3:수송 4:원기본 5:포격 6:저격   |   " \
                "플레이어 공격 7:기본 8:자폭 9:돌파 0:원기본 -:기관총 =:장판   |   B:생체 전함 N:독성 둥지 V:철갑 파쇄자"
        help2 = "WASD 이동 · 좌클릭 사격 · 우클릭 구조물 · Space 무작위 · Q 기절 · E 넉백 · R 재시작"
        surf.blit(self.small.render(help1, True, GREY), (10, 28))
        surf.blit(self.small.render(help2, True, GREY), (10, 45))


# =====================================================================
# 4. 실행
# =====================================================================
def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("몬스터(좀비) 테스트")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("malgungothic", 16)
    small = pygame.font.SysFont("malgungothic", 12)
    game = Game(font, small)
    spawn_map = dict(SPAWN_KEYS)

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    game.reset()
                elif event.key == pygame.K_g:
                    game.show_range = not game.show_range
                elif event.key == pygame.K_m:
                    game.solo = not game.solo
                elif event.key == pygame.K_q:
                    game.debug_stun()
                elif event.key == pygame.K_e:
                    game.debug_knockback()
                elif event.key == pygame.K_SPACE and not game.over:
                    game.spawn(random.choice(MONSTER_TYPES))
                elif event.key in spawn_map and not game.over:
                    game.spawn(spawn_map[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                game.toggle_structure(event.pos)

        if pygame.mouse.get_pressed()[0]:
            game.player_shoot(pygame.mouse.get_pos())
        game.update(dt, pygame.key.get_pressed())
        game.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    if "--stats" in sys.argv:
        print_stat_table()
    else:
        main()
