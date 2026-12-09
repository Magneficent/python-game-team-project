# 솔로 버전 몬스터 시험 화면
# TEAM_PROMPT 규칙: 입력 받기 -> Game 호출 -> 그리기. 그리기는 여기서만 한다.
# 팀원 main.py와 합칠 때: '몬스터 그리기' 구역(draw_monsters_ground, draw_monsters, draw_monster_effects와 그 도우미)만 옮긴다.
#
# 조작 (시험용): WASD 이동, 마우스 조준, 왼쪽 클릭 사격, 오른쪽 클릭 벽 짓기
#   N 쉬는 시간 끝내고 다음 웨이브, 1~6 일반 몬스터 (돌격병, 추적자, 거대병, 돌파병, 수송병, 자폭병), I 철갑 파쇄자, O 독성 둥지
#   G 무적 켜기/끄기, K 몬스터 모두 없애기, R 처음부터, Esc 끝
import math
import random

import pygame
from pygame.math import Vector2 as Vec

import config as C
import resources as R
from logic import Game

# =====================================================================
# [작성: AI(Claude)] 몬스터 그리기 (이 구역을 팀원 main.py에 옮김)
# =====================================================================
ZOMBIE_ZOOM = 1.5 #화면에서 잘 보이게 몸만 키움 (판정 크기는 그대로)
BOSS_ZOOM = 1.25
ZOMBIE_ART = { #종류 -> (에셋 폴더, 파일 이름 앞부분)
    "runner": ("zombie_basic/base_melee", "base_melee"),
    "chaser": ("zombie_basic/player_melee", "player_melee"),
    "tank": ("zombie_base_attack/armored", "armored"),
    "breaker": ("zombie_player_attack/charger", "charger"),
    "transport": ("zombie_base_attack/transport", "transport"),
    "suicide": ("zombie_player_attack/bomber", "bomber"),
}
FOOT = (100, 180) #좀비 프레임 안 발 위치 (원본 200px 기준)
ZOMBIE_COLOR = {"runner": (150, 190, 110), "chaser": (200, 120, 100), "tank": (120, 120, 140),
                "breaker": (210, 160, 70), "transport": (160, 120, 200), "suicide": (230, 90, 60)}
_PE = "zombie_player_attack/effects/sheets/"
_NS = "boss/toxic_nest"
_NE = "boss/toxic_nest/effects/sheets/"
_CR = "boss/iron_crusher"
_CE = "boss/iron_crusher/effects/sheets/"
_cache = {}


def dir4(v):
    #방향 -> 'SE' / 'SW' / 'NE' / 'NW' (화면 y는 아래로)
    return ("N" if v.y < 0 else "S") + ("W" if v.x < 0 else "E")


def blit_img(surf, img, pos, anchor=None, zoom=1.0):
    #anchor(원본 px)를 pos에 두고 그림. anchor가 없으면 가운데
    if anchor is None:
        surf.blit(img, img.get_rect(center=(round(pos[0]), round(pos[1]))))
    else:
        k = R.SCALE * zoom
        surf.blit(img, (round(pos[0] - anchor[0] * k), round(pos[1] - anchor[1] * k)))


def blit_layer(surf, path, i, zoom, pos, anchor=None, flash=False):
    #스프라이트 한 장 (+ 맞았으면 하얀 실루엣). 파일이 없으면 False
    img = R.frame(path, i, zoom)
    if img is None:
        return False
    blit_img(surf, img, pos, anchor, zoom)
    if flash:
        white = R.frame("hit_flash/" + path, i, zoom)
        if white is not None:
            blit_img(surf, white, pos, anchor, zoom)
    return True


def blit_from_pivot(surf, img, pivot, v):
    #오른쪽을 향한 이미지의 왼쪽 가운데를 pivot에 두고 v 방향으로 돌려서 그림 (돌진 경로·산성 부채꼴)
    key = ("pad", id(img))
    if key not in _cache:
        w, h = img.get_size()
        pad = pygame.Surface((w * 2, h), pygame.SRCALPHA)
        pad.blit(img, (w, 0))
        _cache[key] = (img, pad)
    r = pygame.transform.rotate(_cache[key][1], -math.degrees(math.atan2(v.y, v.x)))
    surf.blit(r, r.get_rect(center=(round(pivot[0]), round(pivot[1]))))


def strip(img, n):
    #경로 조각을 가로로 n개 이어 붙임
    n = max(1, n)
    key = ("strip", id(img), n)
    if key not in _cache:
        w, h = img.get_size()
        s = pygame.Surface((w * n, h), pygame.SRCALPHA)
        for i in range(n):
            s.blit(img, (i * w, 0))
        _cache[key] = (img, s)
    return _cache[key][1]


def foot_anchor(radius):
    #발이 판정 원의 아래쪽 끝에 오도록
    return FOOT[0], FOOT[1] - radius / (R.SCALE * ZOMBIE_ZOOM)


def flashing(m):
    return m.hit_t < 0.07


# ---------- 일반 몬스터 ----------
def zombie_pose(m):
    #-> (모션, 프레임 번호)
    if m.mode == "fuse": #자폭병: 퓨즈 끝에 attack 프레임 10(폭발 섬광)이 오도록
        boom = m.d["fuse"]["time"] - 10 / 15
        if m.mode_t >= boom:
            return "attack", (m.mode_t - boom) * 15
        return "special", m.mode_t * 15 % 15
    if m.mode == "charge":
        return "special_loop", m.age * 15 % 15
    if m.mode == "attack" and m.kind != "transport": #수송병은 공격 모션이 없음
        return "attack", m.mode_t * 15 % 15
    return "move", m.age * 15 % 15


def draw_zombie(surf, m):
    folder, prefix = ZOMBIE_ART[m.kind]
    motion, i = zombie_pose(m)
    path = f"{folder}/sheets/{prefix}_{motion}_{dir4(m.face)}.png"
    if m.mode == "fuse": #폭발 범위
        pygame.draw.circle(surf, (230, 90, 60), m.pos, m.d["fuse"]["radius"], 1)
    if not blit_layer(surf, path, i, ZOMBIE_ZOOM, m.pos, foot_anchor(m.radius), flashing(m)):
        pygame.draw.circle(surf, ZOMBIE_COLOR[m.kind], m.pos, m.radius)


# ---------- 철갑 파쇄자 ----------
def iron_layers(motion, d, plates, rage):
    #광폭화면 광폭화 그림 한 장, 아니면 본체 + 남은 장갑판 (1번부터 깨짐)
    if rage:
        return [f"{_CR}/berserk/sheets/crusher_berserk_{motion}_{d}.png"]
    total = C.IRON["plates"]
    return [f"{_CR}/sheets/crusher_{motion}_{d}.png"] + [
        f"{_CR}/plates/sheets/crusher_plate{k}_{motion}_{d}.png" for k in range(total - plates + 1, total + 1)]


def draw_iron(surf, b):
    if b.mode == "stun":
        motion, i = "stun", b.age * 15 % 15
    elif b.mode == "charge":
        motion, i = "charge_loop", b.age * 15 % 15
    elif b.mode == "warn":
        motion, i = "charge_start", b.mode_t / b.warn_time() * 15
    elif b.mode == "attack":
        motion, i = "attack", b.mode_t * 15 % 15
    else:
        motion, i = "move", b.age * 15 % 15
    ok = True
    for path in iron_layers(motion, dir4(b.face), b.plates, b.rage):
        ok = blit_layer(surf, path, i, BOSS_ZOOM, b.pos, flash=flashing(b)) and ok
    if not ok:
        pygame.draw.circle(surf, (110, 110, 130), b.pos, b.radius)
        pygame.draw.line(surf, (230, 230, 230), b.pos, b.pos + b.face * b.radius, 3)


# ---------- 독성 둥지·분열체 ----------
def acid_pose(b):
    #산성 분출 모션: 분출 순간 = attack 프레임 5
    lead = 5 / 15
    warn = C.ACID["warn"]
    if b.acid_warn is not None and b.acid_warn >= warn - lead:
        return "attack", (b.acid_warn - (warn - lead)) * 15
    if b.acid_fire_t < 10 / 15:
        return "attack", 5 + b.acid_fire_t * 15
    return None


def draw_spray(surf, b):
    #분출 순간 부채꼴 (0.75초)
    if b.acid_fire_t < 0.75:
        who = "nest" if b.kind == "nest" else "split"
        img = R.frame(f"{_NE}acid_fan_{who}_spray.png", b.acid_fire_t * 20)
        if img is not None:
            blit_from_pivot(surf, img, b.pos, b.acid_dir)


def draw_nest(surf, b):
    d = dir4(b.face)
    if b.mode == "emerge": #땅에서 솟아오름 (피격 없음)
        if not blit_layer(surf, f"{_NS}/sheets/nest_emerge_{d}.png", b.mode_t * 8, BOSS_ZOOM, b.pos):
            pygame.draw.circle(surf, (90, 130, 60), b.pos, b.radius * min(1, b.mode_t / C.NEST["emerge"]))
        return
    draw_spray(surf, b)
    if b.mode == "stagger":
        motion, i = "stagger", b.mode_t * 30
    elif acid_pose(b):
        motion, i = acid_pose(b)
    elif b.summon_fx_t < 7 / 15: #소환 순간 = summon 프레임 8
        motion, i = "summon", 8 + b.summon_fx_t * 15
    else:
        motion, i = "move", b.age * 15 % 15
    if not blit_layer(surf, f"{_NS}/sheets/nest_{motion}_{d}.png", i, BOSS_ZOOM, b.pos, flash=flashing(b)):
        pygame.draw.circle(surf, (110, 160, 70), b.pos, b.radius)


def draw_split(surf, b):
    prefix = "split_beta" if b.split_name == "beta" else "split_alpha"
    if b.mode == "fuse":
        img = R.frame(f"{_NE}split_fuse_range_r2_5tile.png", b.mode_t * 15 % 15)
        if img is not None:
            blit_img(surf, img, b.pos)
        else:
            pygame.draw.circle(surf, (230, 90, 60), b.pos, C.SPLIT["fuse"]["radius"], 1)
        lead = 5 / 15 #자폭 순간 = explode 프레임 5
        t = C.SPLIT["fuse"]["time"]
        if b.mode_t >= t - lead:
            motion, i = "explode", (b.mode_t - (t - lead)) * 15
        else:
            motion, i = "fuse", b.age * 15 % 15
    else:
        draw_spray(surf, b)
        if b.mode == "spawn":
            motion, i = "spawn", b.mode_t * 15
        elif acid_pose(b):
            motion, i = acid_pose(b)
        else:
            motion, i = "move", b.age * 15 % 15
    if not blit_layer(surf, f"{_NS}/sheets/{prefix}_{motion}_{dir4(b.face)}.png", i, BOSS_ZOOM, b.pos,
                      flash=flashing(b)):
        pygame.draw.circle(surf, (130, 170, 80), b.pos, b.radius)


# ---------- 바닥 표시 (돌진 경로, 산성 부채꼴 예고, 구덩이) ----------
def draw_lane(surf, m):
    start, end = m.lane
    v = end - start
    if v.length_squared() == 0:
        return
    if m.kind == "breaker":
        path = _PE + "charger_path_segment.png"
    else:
        locked = m.mode == "charge" or m.mode_t >= m.warn_time() - C.IRON["lock"]
        path = _CE + f"charge_path_2tile_segment_{'locked' if locked else 'track'}.png"
    seg = R.frame(path, pygame.time.get_ticks() / 1000 * 15 % 15)
    if seg is not None:
        blit_from_pivot(surf, strip(seg, round(v.length() / C.TILE)), start, v)
    else:
        side = Vec(-v.y, v.x).normalize() * (m.radius if m.kind == "breaker" else C.IRON["lane_width"] / 2)
        pygame.draw.polygon(surf, (200, 80, 60), [start + side, end + side, end - side, start - side], 1)


def draw_cone(surf, b):
    #산성 분출 예고: 조준 중(track) / 방향 고정(locked)
    a = C.ACID
    who = "nest" if b.kind == "nest" else "split"
    name = "telegraph_locked" if b.acid_warn >= a["warn"] - a["lock"] else "telegraph_track"
    img = R.frame(f"{_NE}acid_fan_{who}_{name}.png", pygame.time.get_ticks() / 1000 * 15 % 15)
    if img is not None:
        blit_from_pivot(surf, img, b.pos, b.acid_dir)
    else:
        r = b.radius + a["reach"]
        pts = [b.pos] + [b.pos + b.acid_dir.rotate(t) * r for t in range(-a["arc"] // 2, a["arc"] // 2 + 1, 10)]
        pygame.draw.polygon(surf, (120, 200, 60), pts, 1)


def draw_monsters_ground(surf, game):
    #몬스터·플레이어보다 먼저 (바닥에 깔리는 것)
    for e in game.effects:
        if e["name"] == "crater":
            img = R.frame(_NE + "nest_emerge_crater_fade.png", e["t"] * 6)
            if img is not None:
                blit_img(surf, img, e["pos"])
    for m in game.monsters:
        if getattr(m, "lane", None) is not None:
            draw_lane(surf, m)
        if getattr(m, "acid_warn", None) is not None:
            draw_cone(surf, m)


def draw_monsters(surf, game):
    for m in sorted(game.monsters, key=lambda m: m.pos.y): #아래쪽에 있는 것이 앞에 보이게
        if m.kind == "iron":
            draw_iron(surf, m)
        elif m.kind == "nest":
            draw_nest(surf, m)
        elif m.kind == "split":
            draw_split(surf, m)
        else:
            draw_zombie(surf, m)


def draw_monster_effects(surf, game):
    #폭발, 사망 모션, 장갑판 깨짐
    for e in game.effects:
        k = e["t"] / e["dur"] * 15
        name = e["name"]
        if name == "explosion":
            if not blit_layer(surf, _PE + "bomber_explosion_r2tile.png", k, 1.0, e["pos"]):
                pygame.draw.circle(surf, (255, 160, 60), e["pos"], e["radius"], 3)
        elif name == "split_explosion":
            if not blit_layer(surf, _NE + "split_explosion_r2_5tile.png", k, 1.0, e["pos"]):
                pygame.draw.circle(surf, (180, 230, 80), e["pos"], e["radius"], 3)
        elif name == "plate_break":
            blit_layer(surf, _CE + "plate_break.png", k, BOSS_ZOOM, e["pos"])
        elif name == "death":
            folder, prefix = ZOMBIE_ART[e["kind"]]
            r = C.MONSTERS[e["kind"]]["radius"]
            blit_layer(surf, f"{folder}/sheets/{prefix}_death_{dir4(e['face'])}.png", k, ZOMBIE_ZOOM,
                       e["pos"], foot_anchor(r))
        elif name == "boss_death":
            d = dir4(e["face"])
            if e["kind"] == "nest":
                blit_layer(surf, f"{_NS}/sheets/nest_death_{d}.png", k, BOSS_ZOOM, e["pos"])
            else:
                for path in iron_layers("death", d, e["plates"], e["rage"]):
                    blit_layer(surf, path, k, BOSS_ZOOM, e["pos"])


# =====================================================================
# 보스·무리 예고 표시, 보스·무리 체력바, 알림 문구
# =====================================================================
def draw_warns(surf, game, font):
    #예고 지점: 깜빡이는 원 + 남은 초
    blink = (pygame.time.get_ticks() // 250) % 2 == 0
    for w in game.warns:
        r = C.IRON["radius"] if w["kind"] == "iron" else C.NEST["radius"] if w["kind"] == "nest" else 60
        pygame.draw.circle(surf, (255, 80, 60) if blink else (255, 180, 60), w["pos"], r, 3)
        name = C.BOSS_NAMES.get(w["kind"]) or C.ELITES[w["kind"]]["name"]
        t = font.render("{} {:.1f}".format(name, w["t"]), True, (255, 220, 200))
        surf.blit(t, t.get_rect(center=(w["pos"].x, w["pos"].y - r - 12)))


def draw_bar(surf, font, y, name, hp, max_hp, color):
    w, x = 420, (C.WIDTH - 420) / 2
    pygame.draw.rect(surf, (30, 30, 30), (x, y, w, 14))
    pygame.draw.rect(surf, color, (x, y, w * max(hp, 0) / max_hp, 14))
    pygame.draw.rect(surf, (230, 230, 230), (x, y, w, 14), 1)
    t = font.render(name, True, (240, 240, 240))
    surf.blit(t, t.get_rect(midbottom=(C.WIDTH / 2, y - 1)))


def draw_wave_ui(surf, game, font, big):
    y = 86
    for m in game.monsters: #보스 체력바 (분열체는 둘 다)
        if m.is_boss and m.mode != "emerge":
            extra = " (광폭화)" if m.kind == "iron" and m.rage else ""
            draw_bar(surf, font, y, m.d["name"] + extra, m.hp, m.max_hp, (200, 60, 50))
            y += 36
    alive = [m for m in game.elite_members if not m.dead]
    if alive: #무리 체력바: 남은 멤버 체력 합
        draw_bar(surf, font, y, game.elite_name, sum(m.hp for m in alive), game.elite_max_hp, (220, 150, 50))
    draw_warns(surf, game, font)
    if game.notice_t > 0:
        t = big.render(game.notice, True, (255, 240, 200))
        surf.blit(t, t.get_rect(center=(C.WIDTH / 2, C.HEIGHT / 2 - 120)))
    if game.phase == "break":
        t = font.render("다음 웨이브 {} - {:.0f}초 (N: 바로 시작)".format(game.wave + 1, game.timer), True, (200, 230, 255))
        surf.blit(t, t.get_rect(center=(C.WIDTH / 2, C.HEIGHT - 24)))
    elif game.phase == "wave":
        t = font.render("웨이브 {}/{}".format(game.wave, len(C.WAVES)), True, (200, 230, 255))
        surf.blit(t, t.get_rect(center=(C.WIDTH / 2, C.HEIGHT - 24)))


# =====================================================================
# [작성: AI(Claude)] 시험용 화면 (팀원 main.py가 오면 버림)
# =====================================================================
KEYS = {pygame.K_1: "runner", pygame.K_2: "chaser", pygame.K_3: "tank",
        pygame.K_4: "breaker", pygame.K_5: "transport", pygame.K_6: "suicide"}


def edge_point(radius):
    #시험용: 화면 가장자리 무작위 위치
    side = random.randrange(4)
    if side == 0:
        return Vec(random.uniform(radius, C.WIDTH - radius), radius)
    if side == 1:
        return Vec(random.uniform(radius, C.WIDTH - radius), C.HEIGHT - radius)
    if side == 2:
        return Vec(radius, random.uniform(radius, C.HEIGHT - radius))
    return Vec(C.WIDTH - radius, random.uniform(radius, C.HEIGHT - radius))


def draw_world(screen, game, font, big=None):
    screen.fill((44, 48, 44))
    for x in range(0, C.WIDTH, C.TILE): #옅은 격자
        pygame.draw.line(screen, (52, 57, 52), (x, 0), (x, C.HEIGHT))
    for y in range(0, C.HEIGHT, C.TILE):
        pygame.draw.line(screen, (52, 57, 52), (0, y), (C.WIDTH, y))
    draw_monsters_ground(screen, game)
    pygame.draw.circle(screen, (80, 140, 220), game.base_pos, C.BASE_RADIUS)
    for w in game.walls:
        pygame.draw.rect(screen, (140, 120, 90), (w.pos.x - 20, w.pos.y - 20, 40, 40))
    draw_monsters(screen, game)
    p = game.player
    pygame.draw.circle(screen, (240, 220, 120), p.pos, p.radius)
    pygame.draw.line(screen, (240, 240, 240), p.pos, p.pos + p.aim * 24, 3)
    for b in game.bullets:
        pygame.draw.circle(screen, (255, 250, 200), b.pos, C.BULLET_RADIUS)
    draw_monster_effects(screen, game)

    lines = ["거점 {:.0f}/{}   체력 {:.0f}/{}   골드 {}   몬스터 {}{}".format(
        game.base_hp, C.BASE_HP, p.hp, p.max_hp, game.gold, len(game.monsters), "   [무적]" if game.god else ""),
        "N 다음 웨이브 / 1~6 일반 몬스터, I 철갑 파쇄자, O 독성 둥지 / 오른쪽 클릭 벽 / G 무적 K 지우기 R 처음"]
    for i, text in enumerate(lines):
        screen.blit(font.render(text, True, (235, 235, 235)), (10, 8 + i * 20))
    draw_wave_ui(screen, game, font, big or font)
    if game.phase in ("lose", "win"):
        t = (big or font).render("패배 - R로 다시" if game.phase == "lose" else "승리! - R로 다시", True,
                                 (255, 120, 120) if game.phase == "lose" else (150, 255, 150))
        screen.blit(t, t.get_rect(center=(C.WIDTH / 2, C.HEIGHT / 2 - 60)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT))
    pygame.display.set_caption("몬스터 시험 (솔로 버전)")
    font = pygame.font.SysFont("malgungothic", 15)
    big = pygame.font.SysFont("malgungothic", 28, bold=True)
    clock = pygame.time.Clock()
    game = Game()
    running = True
    while running:
        dt = min(clock.tick(C.FPS) / 1000, 0.05)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in KEYS:
                    kind = KEYS[ev.key]
                    game.spawn_monster(kind, edge_point(C.MONSTERS[kind]["radius"]))
                elif ev.key == pygame.K_i:
                    game.spawn_boss("iron", edge_point(C.IRON["radius"]))
                elif ev.key == pygame.K_o:
                    game.spawn_boss("nest", game.nest_start_point(random.uniform(0, 360)))
                elif ev.key == pygame.K_n:
                    game.skip_break()
                elif ev.key == pygame.K_g:
                    game.god = not game.god
                elif ev.key == pygame.K_k:
                    game.monsters.clear()
                elif ev.key == pygame.K_r:
                    game = Game()
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 3:
                game.build_wall(ev.pos)
        keys = pygame.key.get_pressed()
        move = Vec((keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT]),
                   (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP]))
        aim = Vec(pygame.mouse.get_pos()) - game.player.pos
        game.update(dt, move, aim, pygame.mouse.get_pressed()[0])
        game.events.clear() #소리는 팀원 main.py가 재생 (시험 화면에서는 비우기만)
        draw_world(screen, game, font, big)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
