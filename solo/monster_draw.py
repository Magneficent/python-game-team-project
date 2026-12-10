# 좌표 바꾸기(scr, px), 스프라이트 도우미, 몬스터·바닥·효과 그리기 (draw_overlay는 제외)
# draw_overlay: SOLO_MONSTER/main.py의 draw_warns·draw_wave_ui(사람 작성)를 옮겨 카메라 좌표에 맞춤
# 몬스터 그리기 (SOLO_MONSTER/main.py의 '몬스터 그리기' 구역을 옮김)
# 좌표는 타일 단위. UI의 카메라(camera = 화면 왼쪽 위의 타일 좌표)를 받아 화면 픽셀로 바꿔 그린다.
# main.py(UI)의 draw_world가 순서대로 부름:
#   draw_ground  - 바닥 표시 (돌진 경로, 산성 예고, 구덩이). 몬스터·플레이어보다 먼저
#   draw_bodies  - 몬스터 몸 (일반 6종, 철갑 파쇄자, 독성 둥지·분열체)
#   draw_effects - 폭발, 사망 모션, 장갑판 깨짐. 플레이어보다 나중
# 그 위에 PreviewScene이 draw_overlay로 예고 지점·알림 문구·쉬는 시간을 그림 (보스 체력바는 UI HUD가 그림)
import math

import pygame
from pygame.math import Vector2 as Vec

import config as S
import resources as R

ANIM_FPS = 10 #걷기·루프 모션 속도 (UI 플레이어 걷기와 같게)
ART = { #종류 -> 몸 시트 이름 앞부분 (zombies 폴더 기준). 파일 = 앞부분_동작.png
    "runner": "base_melee/base_melee",
    "chaser": "player_melee/player_melee",
    "tank": "armored/armored",
    "breaker": "charger/charger",
    "transport": "transport/transport",
    "suicide": "bomber/bomber",
#[AI: ChatGPT] 시작
}
#[AI] 끝
SHADOW = {"tank": "zombie_shadow_large.png", "iron": "bosses/boss_shadow_2x2.png",
          "split": "bosses/boss_shadow_2x2.png", "nest": "bosses/boss_shadow_3x3.png"} #나머지는 zombie_shadow.png
#[AI: ChatGPT] 시작
ZOMBIE_COLOR = {"runner": (150, 190, 110), "chaser": (200, 120, 100), "tank": (120, 120, 140),
                "breaker": (210, 160, 70), "transport": (160, 120, 200), "suicide": (230, 90, 60)}
#[AI] 끝
_FX = "effects/"
_BFX = "bosses/effects/"
_NS = "bosses/toxic_nest/"
_CR = "bosses/iron_crusher/"
#[AI: ChatGPT] 시작
_cache = {}
_cam = (0.0, 0.0) #지금 그리는 화면의 카메라 (타일)


# ---------- 좌표 바꾸기 ----------
def scr(pos):
    #타일 좌표 -> 화면 픽셀
    return Vec((pos[0] - _cam[0]) * S.TILE, (pos[1] - _cam[1]) * S.TILE)


def px(length):
    #타일 길이 -> 픽셀 길이
    return length * S.TILE


# ---------- 스프라이트 도우미 ----------
#[AI] 끝
def row(v):
    #방향 -> 시트 줄 (아래/위/왼쪽/오른쪽). UI draw_player처럼 더 큰 축 쪽으로
    if abs(v.x) > abs(v.y):
        facing = "left" if v.x < 0 else "right"
    else:
        facing = "up" if v.y < 0 else "down"
    return S.DRAW_ROWS[facing]


def blit_center(surf, img, pos):
    surf.blit(img, img.get_rect(center=(round(pos[0]), round(pos[1]))))


def blit_body(surf, path, face, i, pos, loop=False, flash=False):
    #몸 시트 한 프레임 (+ 맞았으면 하얀 실루엣). 파일이 없으면 False
    img = R.body(path, row(face), i, loop)
    if img is None:
        return False
    blit_center(surf, img, pos)
    if flash:
        white = R.body(R.flash_path(path), row(face), i, loop)
        if white is not None:
            blit_center(surf, white, pos)
    return True


def blit_shadow(surf, kind, path, pos):
    #발밑 그림자 (UI 플레이어처럼 원본 크기). path = 발 위치를 잴 몸 시트
    img = R.image(SHADOW.get(kind, "zombie_shadow.png"))
    if img is not None:
        y = pos[1] + R.foot(path) - img.get_height() / 2
        surf.blit(img, (round(pos[0] - img.get_width() / 2), round(y)))


def span(path, t, duration):
    #duration초 동안 시트 한 바퀴를 재생할 때 t초의 프레임 번호
    return t / duration * R.count(path)


#[AI: ChatGPT] 시작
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


def flashing(m):
    return m.hit_t < 0.07
#[AI] 끝


def ticks_frame():
    #바닥 표시 루프용 프레임 (게임 상태와 상관없이 흐름)
    return pygame.time.get_ticks() / 1000 * ANIM_FPS


#[AI: ChatGPT] 시작
# ---------- 일반 몬스터 ----------
#[AI] 끝
def zombie_frame(m, base):
    #-> (시트 경로, 프레임 번호, 반복 여부)
    def sheet(motion):
        return f"{base}_{motion}.png"
    if m.mode == "fuse": #자폭병: 퓨즈 루프 뒤, 폭발 프레임(attack 4)이 퓨즈 끝에 오도록
        boom = m.d["fuse"]["time"] - 4 / ANIM_FPS
        if m.mode_t >= boom:
            return sheet("attack"), (m.mode_t - boom) * ANIM_FPS, False
        return sheet("special"), m.mode_t * ANIM_FPS, True
    if m.mode == "warn": #돌파병 돌진 준비 (모션을 예고 시간에 맞춰 늘림)
        return sheet("special_start"), span(sheet("special_start"), m.mode_t, m.d["charge"]["warn"]), False
    if m.mode == "charge":
        return sheet("special_loop"), m.age * ANIM_FPS, True
    if m.mode == "attack" and m.kind != "transport": #수송병은 공격 모션이 없음
        every = S.MONSTER_SOUND["attack_every"]
        return sheet("attack"), span(sheet("attack"), m.mode_t % every, every), False
    return sheet("walk"), m.age * ANIM_FPS, True


#[AI: ChatGPT] 시작
def draw_zombie(surf, m):
#[AI] 끝
    base = ART[m.kind]
    path, i, loop = zombie_frame(m, base)
    #[AI: ChatGPT] 시작
    at = scr(m.pos)
    if m.mode == "fuse": #폭발 범위
        pygame.draw.circle(surf, (230, 90, 60), at, px(m.d["fuse"]["radius"]), 1)
    #[AI] 끝
    blit_shadow(surf, m.kind, f"{base}_walk.png", at)
    if not blit_body(surf, path, m.face, i, at, loop, flashing(m)):
        #[AI: ChatGPT] 시작
        pygame.draw.circle(surf, ZOMBIE_COLOR[m.kind], at, px(m.radius))


# ---------- 철갑 파쇄자 ----------
        #[AI] 끝
def iron_layers(motion, plates, rage):
    #광폭화면 광폭화 그림 한 장, 아니면 본체 + 남은 장갑판 (1번부터 깨짐)
    if rage:
        return [f"{_CR}berserk/crusher_berserk_{motion}.png"]
    total = S.IRON["plates"]
    return [f"{_CR}crusher_{motion}.png"] + [
        f"{_CR}plates/crusher_plate{k}_{motion}.png" for k in range(total - plates + 1, total + 1)]


#[AI: ChatGPT] 시작
def draw_iron(surf, b):
    if b.mode == "stun":
#[AI] 끝
        motion, i, loop = "stun", b.age * ANIM_FPS, True
    #[AI: ChatGPT] 시작
    elif b.mode == "charge":
    #[AI] 끝
        motion, i, loop = "charge_loop", b.age * ANIM_FPS, True
    #[AI: ChatGPT] 시작
    elif b.mode == "warn":
    #[AI] 끝
        motion, i, loop = "charge_start", span(f"{_CR}crusher_charge_start.png", b.mode_t, b.warn_time()), False
    #[AI: ChatGPT] 시작
    elif b.mode == "attack":
    #[AI] 끝
        every = S.MONSTER_SOUND["attack_every"]
        motion, i, loop = "attack", span(f"{_CR}crusher_attack.png", b.mode_t % every, every), False
    #[AI: ChatGPT] 시작
    else:
    #[AI] 끝
        motion, i, loop = "move", b.age * ANIM_FPS, True
    #[AI: ChatGPT] 시작
    at = scr(b.pos)
    #[AI] 끝
    blit_shadow(surf, "iron", f"{_CR}crusher_move.png", at)
    #[AI: ChatGPT] 시작
    ok = True
    #[AI] 끝
    for path in iron_layers(motion, b.plates, b.rage):
        ok = blit_body(surf, path, b.face, i, at, loop, flashing(b)) and ok
    #[AI: ChatGPT] 시작
    if not ok:
        pygame.draw.circle(surf, (110, 110, 130), at, px(b.radius))
        pygame.draw.line(surf, (230, 230, 230), at, at + b.face * px(b.radius), 3)


# ---------- 독성 둥지·분열체 ----------
    #[AI] 끝
def acid_frame(b):
    #산성 분출 모션 프레임: 분출 순간 = attack 프레임 3 (분출 중이 아니면 None)
    lead = 3 / ANIM_FPS
    warn = S.ACID["warn"]
    if b.acid_warn is not None and b.acid_warn >= warn - lead:
        return (b.acid_warn - (warn - lead)) * ANIM_FPS
    if b.acid_fire_t < 4 / ANIM_FPS:
        return 3 + b.acid_fire_t * ANIM_FPS
    return None


#[AI: ChatGPT] 시작
def draw_spray(surf, b):
#[AI] 끝
    #분출 순간 부채꼴 (8프레임)
    if b.acid_fire_t < 8 / ANIM_FPS:
        #[AI: ChatGPT] 시작
        who = "nest" if b.kind == "nest" else "split"
        #[AI] 끝
        img = R.effect(f"{_BFX}acid_fan_{who}_spray.png", b.acid_fire_t * ANIM_FPS, 8)
        #[AI: ChatGPT] 시작
        if img is not None:
            blit_from_pivot(surf, img, scr(b.pos), b.acid_dir)
        #[AI] 끝


def draw_nest(surf, b):
    at = scr(b.pos)
    if b.mode == "emerge": #땅에서 솟아오름 (피격 없음)
        path = f"{_NS}nest_emerge.png"
        if not blit_body(surf, path, b.face, span(path, b.mode_t, S.NEST["emerge"]), at):
            pygame.draw.circle(surf, (90, 130, 60), at, px(b.radius) * min(1, b.mode_t / S.NEST["emerge"]))
        return
    draw_spray(surf, b)
    loop = False
    if b.mode == "stagger":
        motion, i = "stagger", span(f"{_NS}nest_stagger.png", b.mode_t, S.NEST["stagger"])
    elif acid_frame(b) is not None:
        motion, i = "attack", acid_frame(b)
    elif b.summon_fx_t < 4 / ANIM_FPS: #소환 순간 = summon 프레임 4
        motion, i = "summon", 4 + b.summon_fx_t * ANIM_FPS
    else:
        motion, i, loop = "move", b.age * ANIM_FPS, True
    blit_shadow(surf, "nest", f"{_NS}nest_move.png", at)
    if not blit_body(surf, f"{_NS}nest_{motion}.png", b.face, i, at, loop, flashing(b)):
        pygame.draw.circle(surf, (110, 160, 70), at, px(b.radius))


#[AI: ChatGPT] 시작
def draw_split(surf, b):
#[AI] 끝
    prefix = f"{_NS}split_beta" if b.split_name == "beta" else f"{_NS}split_alpha"
    #[AI: ChatGPT] 시작
    at = scr(b.pos)
    #[AI] 끝
    loop = False
    #[AI: ChatGPT] 시작
    if b.mode == "fuse":
    #[AI] 끝
        img = R.effect(f"{_BFX}split_fuse_range_r2_5tile.png", b.mode_t * ANIM_FPS, 6, loop=True)
        #[AI: ChatGPT] 시작
        if img is not None:
        #[AI] 끝
            blit_center(surf, img, at)
        #[AI: ChatGPT] 시작
        else:
            pygame.draw.circle(surf, (230, 90, 60), at, px(S.SPLIT["fuse"]["radius"]), 1)
        #[AI] 끝
        lead = 4 / ANIM_FPS #자폭 순간 = explode 프레임 4
        #[AI: ChatGPT] 시작
        t = S.SPLIT["fuse"]["time"]
        if b.mode_t >= t - lead:
        #[AI] 끝
            motion, i = "explode", (b.mode_t - (t - lead)) * ANIM_FPS
        #[AI: ChatGPT] 시작
        else:
        #[AI] 끝
            motion, i, loop = "fuse", b.age * ANIM_FPS, True
    #[AI: ChatGPT] 시작
    else:
        draw_spray(surf, b)
        if b.mode == "spawn":
    #[AI] 끝
            motion, i = "spawn", span(f"{prefix}_spawn.png", b.mode_t, S.SPLIT["spawn_time"])
        elif acid_frame(b) is not None:
            motion, i = "attack", acid_frame(b)
        #[AI: ChatGPT] 시작
        else:
        #[AI] 끝
            motion, i, loop = "move", b.age * ANIM_FPS, True
    blit_shadow(surf, "split", f"{prefix}_move.png", at)
    if not blit_body(surf, f"{prefix}_{motion}.png", b.face, i, at, loop, flashing(b)):
        #[AI: ChatGPT] 시작
        pygame.draw.circle(surf, (130, 170, 80), at, px(b.radius))


# ---------- 바닥 표시 (돌진 경로, 산성 부채꼴 예고, 구덩이) ----------
def draw_lane(surf, m):
    start, end = scr(m.lane[0]), scr(m.lane[1])
    v = end - start
    if v.length_squared() == 0:
        return
    if m.kind == "breaker":
        #[AI] 끝
        path = _FX + "charger_path_segment.png"
    #[AI: ChatGPT] 시작
    else:
        locked = m.mode == "charge" or m.mode_t >= m.warn_time() - S.IRON["lock"]
    #[AI] 끝
        path = _BFX + f"crusher_charge_path_2tile_segment_{'locked' if locked else 'track'}.png"
    seg = R.effect(path, ticks_frame(), 6, loop=True)
    #[AI: ChatGPT] 시작
    if seg is not None:
    #[AI] 끝
        blit_from_pivot(surf, strip(seg, round(v.length() / seg.get_width())), start, v)
    #[AI: ChatGPT] 시작
    else:
        half = m.radius if m.kind == "breaker" else S.IRON["lane_width"] / 2
        side = Vec(-v.y, v.x).normalize() * px(half)
        pygame.draw.polygon(surf, (200, 80, 60), [start + side, end + side, end - side, start - side], 1)


def draw_cone(surf, b):
    #산성 분출 예고: 조준 중(track) / 방향 고정(locked)
    a = S.ACID
    who = "nest" if b.kind == "nest" else "split"
    name = "telegraph_locked" if b.acid_warn >= a["warn"] - a["lock"] else "telegraph_track"
    #[AI] 끝
    img = R.effect(f"{_BFX}acid_fan_{who}_{name}.png", ticks_frame(), 6, loop=True)
    #[AI: ChatGPT] 시작
    at = scr(b.pos)
    if img is not None:
        blit_from_pivot(surf, img, at, b.acid_dir)
    else:
        r = px(b.radius + a["reach"])
        pts = [at] + [at + b.acid_dir.rotate(t) * r for t in range(-a["arc"] // 2, a["arc"] // 2 + 1, 10)]
        pygame.draw.polygon(surf, (120, 200, 60), pts, 1)


# =====================================================================
# main.py(UI)가 부르는 함수 (camera = 화면 왼쪽 위의 타일 좌표)
# =====================================================================
def draw_ground(surf, game, camera):
    #몬스터·플레이어보다 먼저 (바닥에 깔리는 것)
    global _cam
    _cam = camera
    for e in game.effects:
        if e["name"] == "crater":
    #[AI] 끝
            img = R.effect(_BFX + "nest_emerge_crater_fade.png", e["t"] / e["dur"] * 6, 6, body_scale=True)
            #[AI: ChatGPT] 시작
            if img is not None:
            #[AI] 끝
                blit_center(surf, img, scr(e["pos"]))
    #[AI: ChatGPT] 시작
    for m in game.monsters:
        if getattr(m, "lane", None) is not None:
            draw_lane(surf, m)
        if getattr(m, "acid_warn", None) is not None:
            draw_cone(surf, m)


def draw_bodies(surf, game, camera):
    global _cam
    _cam = camera
    for m in sorted(game.monsters, key=lambda m: m.pos.y): #아래쪽에 있는 것이 앞에 보이게
        if m.kind == "iron":
            draw_iron(surf, m)
        elif m.kind == "nest":
            draw_nest(surf, m)
        elif m.kind == "split":
            draw_split(surf, m)
        else:
            draw_zombie(surf, m)
    #[AI] 끝


def draw_effects(surf, game, camera):
    #폭발, 사망 모션, 장갑판 깨짐
    global _cam
    _cam = camera
    for e in game.effects:
        k = e["t"] / e["dur"]
        name = e["name"]
        at = scr(e["pos"])
        if name == "explosion":
            img = R.effect(_FX + "bomber_explosion_r2tile.png", k * 8, 8)
            if img is not None:
                blit_center(surf, img, at)
            else:
                pygame.draw.circle(surf, (255, 160, 60), at, px(e["radius"]), 3)
        elif name == "split_explosion":
            img = R.effect(_BFX + "split_explosion_r2_5tile.png", k * 8, 8)
            if img is not None:
                blit_center(surf, img, at)
            else:
                pygame.draw.circle(surf, (180, 230, 80), at, px(e["radius"]), 3)
        elif name == "plate_break":
            img = R.effect(_BFX + "plate_break.png", k * 6, 6, body_scale=True)
            if img is not None:
                blit_center(surf, img, at)
        elif name == "death":
            path = f"{ART[e['kind']]}_death.png"
            blit_body(surf, path, e["face"], k * R.count(path), at)
        elif name == "boss_death":
            if e["kind"] == "nest":
                path = f"{_NS}nest_death.png"
                blit_body(surf, path, e["face"], k * R.count(path), at)
            else:
                for path in iron_layers("death", e["plates"], e["rage"]):
                    blit_body(surf, path, e["face"], k * R.count(path), at)


def draw_overlay(surf, game, camera, text):
    #예고 지점(깜빡이는 원 + 남은 초), 알림 문구, 쉬는 시간·웨이브 안내
    #text: UI의 draw_text(surface, 글자, 위치, 크기, 색, center=True)
    global _cam
    _cam = camera
    blink = (pygame.time.get_ticks() // 250) % 2 == 0
    for w in game.warns:
        if w["kind"] == "iron":
            r = S.IRON["radius"]
        elif w["kind"] == "nest":
            r = S.NEST["radius"]
        else:
            r = S.ELITES[w["kind"]]["radius"]
        at = scr(w["pos"])
        pygame.draw.circle(surf, (255, 80, 60) if blink else (255, 180, 60), at, px(r), 3)
        name = S.BOSS_NAMES.get(w["kind"]) or S.ELITES[w["kind"]]["name"]
        text(surf, "{} {:.1f}".format(name, w["t"]), (at.x, at.y - px(r) - 14), 16, (255, 220, 200), center=True)
    w, h = S.SCREEN_SIZE
    if game.notice_t > 0:
        text(surf, game.notice, (w / 2, h / 2 - 140), 30, (255, 240, 200), center=True)
    if game.phase == S.PHASE_SHOP:
        #[AI: Claude] 시작
        # [수정] N키 바로 시작 없음 → 쉬는 시간엔 B키로 상점
        msg = "다음 웨이브 {} - {:.0f}초 (B: 상점)".format(game.wave + 1, max(0, game.timer))
        #[AI] 끝
    elif game.phase == S.PHASE_WAVE:
        msg = "스테이지 {} - 웨이브 {}/{}".format(game.stage, game.wave, len(game.waves))
    else:
        return
    text(surf, msg, (w / 2, 600), 18, (200, 230, 255), center=True)
