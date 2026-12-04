"""게임 화면 그리기 (월드 좌표 -> 화면 좌표).

- 서버가 보낸 state 메시지(타일 단위)를 그리기만 한다. 계산·판정은 하지 않는다.
- 한 번만 일어나는 연출(event 메시지)은 Effects가 받아서 그린다.
- 형식: MOSTER_TEST/몬스터_통신_형식_초안.pdf (검토 전 초안)
- 몬스터 파트가 아닌 부분(거점·구조물·플레이어 그리기)은 몬스터를 확인하려고 임시로 넣은 것:
  [임시-거점] / [임시-구조물] / [임시-플레이어] 태그로 표시 (찾기: grep -rnF "[임시-" client)
"""

import math

import pygame

from client import monster_look as L
from client import settings as S
from client.ui import draw_text, font
from common import protocol as P

TILE = 32  # 월드 1칸이 화면에서 몇 픽셀인지 (임시값)

BG = (34, 38, 46)
GRID = (44, 49, 59)
BASE_COLOR = (90, 160, 110)
STRUCT_COLOR = (150, 120, 80)
PUDDLE_COLOR = (160, 90, 220)
LOB_COLORS = {P.LOB_BLAST: (240, 150, 40), P.LOB_SPORE: (240, 150, 40), P.LOB_PUDDLE: (160, 90, 220)}
YELLOW = (250, 220, 70)


def world_to_screen(x, y, camera=(0, 0)):
    """서버가 보낸 월드 좌표를 화면 좌표로 바꾼다.

    지금은 위에서 내려다보는 직각 2D 기준.
    TODO: 쿼터뷰로 정해지면 이 함수만 바꾸면 된다.
    """
    cx, cy = camera
    return int((x - cx) * TILE), int((y - cy) * TILE)


def px(tiles):
    """타일 길이 -> 픽셀 길이"""
    return max(1, int(tiles * TILE))


def _dir(deg, length):
    r = math.radians(deg)
    return math.cos(r) * length, math.sin(r) * length


def _blink(hz=8):
    return int(pygame.time.get_ticks() / 1000 * hz) % 2 == 0


# ---------------------------------------------------------------
# 월드
# ---------------------------------------------------------------
def draw_world(surface, state, my_id):
    """state 메시지를 받아 맵·거점·구조물·장판·몬스터·플레이어·탄환을 그린다."""
    # TODO: 맵 타일 이미지, 이전 state와 보간해서 부드럽게 움직이기
    surface.fill(BG)
    w, h = surface.get_size()
    for x in range(0, w, TILE):
        pygame.draw.line(surface, GRID, (x, 0), (x, h))
    for y in range(0, h, TILE):
        pygame.draw.line(surface, GRID, (0, y), (w, y))

    for pid, x, y, r, t_left in state.get("puddles", []):
        _draw_puddle(surface, x, y, r, t_left)
    _draw_base(surface, state)
    # [임시-구조물] 건축 담당 그리기 전까지 몬스터 확인용
    for sid, cx, cy, hp in state.get("structures", []):
        rect = pygame.Rect(*world_to_screen(cx, cy), TILE, TILE).inflate(-4, -4)
        pygame.draw.rect(surface, STRUCT_COLOR, rect, border_radius=4)
        draw_text(surface, _fmt(hp), rect.center, 12, S.WHITE, center=True)
    for lob in state.get("lobs", []):
        _draw_lob(surface, *lob)
    # 돌진 경로 / 산성 분출 부채꼴 (몬스터 아래에 깔림)
    for lane in state.get("lanes", []):
        _draw_lane(surface, *lane)
    for cone in state.get("cones", []):
        _draw_cone(surface, *cone)

    bosses = {b["id"]: b for b in state.get("bosses", [])}
    for row in state.get("monsters", []):
        if row[1] in P.BOSS_KINDS:
            _draw_boss(surface, row, bosses.get(row[0]))
        else:
            _draw_monster(surface, row)

    # [임시-플레이어] 플레이어 담당 그리기(캐릭터 이미지 등) 전까지 몬스터 확인용
    for pid, x, y, hp in state.get("players", []):
        pos = world_to_screen(x, y)
        pygame.draw.circle(surface, S.GREEN, pos, px(0.35))
        pygame.draw.circle(surface, S.WHITE if pid == my_id else S.GRAY, pos, px(0.35), 2)

    for bid, src, x, y in state.get("bullets", []):
        color = L.PLAYER_BULLET_COLOR if src == "p" else L.look(src)[0]
        pygame.draw.circle(surface, color, world_to_screen(x, y), 3)


def _fmt(n):
    return f"{n:.1f}".rstrip("0").rstrip(".")


# [임시-거점] 거점 담당 구현 전까지 몬스터 확인용
def _draw_base(surface, state):
    # TODO: 거점 위치를 서버에서 받기 (지금은 server/dummy_data.py의 DUMMY_BASE와 같게 맞춤)
    rect = pygame.Rect(*world_to_screen(1, 18 / 2 - 2), px(2), px(4))
    pygame.draw.rect(surface, BASE_COLOR, rect, border_radius=6)
    draw_text(surface, "거점", rect.center, 16, S.BLACK, center=True)


def _draw_puddle(surface, x, y, r, t_left):
    rad = px(r)
    s = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
    alpha = 70 + int(40 * min(t_left, 1.0))  # 사라질 때 흐려짐
    pygame.draw.circle(s, (*PUDDLE_COLOR, alpha), (rad, rad), rad)
    sx, sy = world_to_screen(x, y)
    surface.blit(s, (sx - rad, sy - rad))


def _draw_lob(surface, lid, kind, sx, sy, tx, ty, t):
    color = LOB_COLORS.get(kind, YELLOW)
    # 착탄 지점 표시 (범위는 포격형/장판형/포자탄 모두 반경 2)
    pygame.draw.circle(surface, color, world_to_screen(tx, ty), px(2), 1)
    # 출발점 -> 목표 직선 위에서 위로 솟는 곡선
    x = sx + (tx - sx) * t
    y = sy + (ty - sy) * t - math.sin(math.pi * t) * L.LOB_ARC_HEIGHT
    pygame.draw.circle(surface, S.WHITE, world_to_screen(x, y), 5)


def _draw_monster(surface, row):
    mid, kind, x, y, hp, flags, aim = row
    color, radius, label, ranged = L.look(kind)
    pos = world_to_screen(x, y)
    r = px(radius)

    pygame.draw.circle(surface, color, pos, r)
    if ranged:
        pygame.draw.circle(surface, S.WHITE, pos, r, 2)
    if flags & P.MF_STUN:
        pygame.draw.circle(surface, YELLOW, pos, r + 4, 2)
    if flags & P.MF_FUSE and _blink():
        pygame.draw.circle(surface, S.RED, pos, px(L.FUSE_BLAST_RADIUS), 1)
        pygame.draw.circle(surface, S.WHITE, pos, r, 3)
    if flags & P.MF_CHARGE and aim is not None:
        pygame.draw.circle(surface, YELLOW, pos, r + 3, 3)
        dx, dy = _dir(aim, TILE)
        pygame.draw.line(surface, YELLOW, pos, (pos[0] + dx, pos[1] + dy), 2)
    if flags & P.MF_BURST and aim is not None:
        for a in (aim - L.MG_SPREAD_DEG / 2, aim + L.MG_SPREAD_DEG / 2):
            dx, dy = _dir(a, TILE)
            pygame.draw.line(surface, color, pos, (pos[0] + dx, pos[1] + dy), 1)
    draw_text(surface, label, (pos[0], pos[1] - r - 8), 11, S.WHITE, center=True)


def _alpha_polygon(surface, pts, fill, line):
    """반투명 다각형 (pts = 화면 좌표)"""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    box = pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    layer = pygame.Surface(box.size, pygame.SRCALPHA)
    pygame.draw.polygon(layer, fill, [(x - box.x, y - box.y) for x, y in pts])
    surface.blit(layer, box.topleft)
    pygame.draw.polygon(surface, line, pts, 2)


def _draw_lane(surface, mid, sx, sy, ex, ey, width, style):
    """돌진 경로: 시작 ~ 끝, 폭 width(타일)"""
    dx, dy = ex - sx, ey - sy
    n = math.hypot(dx, dy)
    if n < 1e-6:
        return
    ox, oy = -dy / n * width / 2, dx / n * width / 2  # 경로에 수직인 반 폭
    pts = [world_to_screen(sx + ox, sy + oy), world_to_screen(ex + ox, ey + oy),
           world_to_screen(ex - ox, ey - oy), world_to_screen(sx - ox, sy - oy)]  # fmt: skip
    _alpha_polygon(surface, pts, *L.LANE_COLORS.get(style, L.LANE_COLORS[P.LANE_WARN]))


def _draw_cone(surface, mid, x, y, direction, arc, reach, style):
    """산성 분출 부채꼴: 가운데 방향 direction(도), 전체 각도 arc(도), 반지름 reach(타일)"""
    steps = 10
    pts = [world_to_screen(x, y)]
    for i in range(steps + 1):
        a = math.radians(direction - arc / 2 + arc * i / steps)
        pts.append(world_to_screen(x + math.cos(a) * reach, y + math.sin(a) * reach))
    _alpha_polygon(surface, pts, *L.CONE_COLORS.get(style, L.CONE_COLORS[P.CONE_WARN]))


def _draw_boss(surface, row, info):
    """보스 공통: 정사각형 몸통 + 종류별 부위 + 체력바 + 이름"""
    mid, kind, x, y, hp, flags, aim = row
    color, _, label, _ = L.look(kind)
    half = px(L.BOSS_HALVES.get(kind, L.BOSS_HALF))
    cx, cy = world_to_screen(x, y)
    rect = pygame.Rect(cx - half, cy - half, half * 2, half * 2)

    body = color
    if flags & (P.MF_STAGGER | P.MF_STUN):
        body = L.STUN_BODY_COLOR
    elif flags & P.MF_RAGE:
        body = L.IRON_RAGE_COLOR
    if kind == P.MK_NEST_SPLIT and flags & P.MF_FUSE:
        body = L.STUN_BODY_COLOR if _blink() else (200, 80, 80)  # 자폭 퓨즈 깜빡임
        # 자폭 범위 (분열체를 따라 움직임)
        pygame.draw.circle(surface, S.RED, (cx, cy), px(L.SPLIT_BLAST_RADIUS), 2)
    pygame.draw.rect(surface, body, rect, border_radius=6)
    pygame.draw.rect(surface, S.WHITE, rect, 2, border_radius=6)

    if kind == P.MK_BOSS_TRANSPORT:
        _draw_transport_parts(surface, cx, cy, half, info)
    elif kind == P.MK_BOSS_IRON:
        _draw_iron_parts(surface, rect, flags, aim, info)
    if kind == P.MK_NEST_SPLIT and info and info.get("name"):
        label = info["name"]

    # 체력바 + 이름
    max_hp = info["max_hp"] if info else max(hp, 1)
    bar = pygame.Rect(rect.left, rect.top - 10, rect.w, 5)
    pygame.draw.rect(surface, (60, 20, 20), bar)
    pygame.draw.rect(surface, S.RED, (bar.x, bar.y, int(bar.w * max(hp, 0) / max_hp), bar.h))
    draw_text(surface, f"{label} {_fmt(hp)}", (rect.centerx, rect.top - 20), 12, S.WHITE, center=True)


def _draw_transport_parts(surface, cx, cy, half, info):
    """생체 전함: 요격 포탑 (우·좌·하·상) + 포격포"""
    # 대기 하늘색 / 연사 노랑 / 무력화 회색
    turrets = info["turrets"] if info else [P.TURRET_IDLE] * 4
    tr = px(L.BOSS_TURRET_R)
    for (dx, dy), st in zip(L.BOSS_TURRET_DIRS, turrets):
        p = (cx + dx * half, cy + dy * half)
        c = {P.TURRET_BURST: YELLOW, P.TURRET_DISABLED: (90, 90, 90)}.get(st, (120, 200, 220))
        pygame.draw.circle(surface, c, p, tr)
        pygame.draw.line(surface, S.WHITE, p, (p[0] + dx * tr * 1.6, p[1] + dy * tr * 1.6), 3)

    # 포격포 (피해를 받지 않음)
    pygame.draw.circle(surface, (240, 170, 60), (cx, cy), px(L.BOSS_CANNON_R))
    pygame.draw.circle(surface, S.WHITE, (cx, cy), px(L.BOSS_CANNON_R), 2)


def _draw_iron_parts(surface, rect, flags, aim, info):
    """철갑 파쇄자: 바라보는 방향(aim) + 정면 장갑판"""
    if flags & P.MF_CHARGE:
        pygame.draw.rect(surface, YELLOW, rect.inflate(6, 6), 3, border_radius=8)
    if aim is None:
        return
    half = rect.w / 2
    cx, cy = rect.center
    fx, fy = _dir(aim, 1)  # 바라보는 방향 단위 벡터
    pygame.draw.line(surface, S.WHITE, (cx, cy), (cx + fx * half * 0.9, cy + fy * half * 0.9), 3)
    plates = info["plates"] if info else 0
    plates_max = info["plates_max"] if info else 3
    perp = (-fy, fx)
    front = (cx + fx * (half + 5), cy + fy * (half + 5))
    gap, plen = px(0.6), px(0.25)
    for i in range(plates_max):
        k = i - (plates_max - 1) / 2
        c = (front[0] + perp[0] * k * gap, front[1] + perp[1] * k * gap)
        a = (c[0] - perp[0] * plen, c[1] - perp[1] * plen)
        b = (c[0] + perp[0] * plen, c[1] + perp[1] * plen)
        if i < plates:
            pygame.draw.line(surface, L.IRON_PLATE_COLOR, a, b, 6)
        else:
            pygame.draw.line(surface, L.IRON_PLATE_BROKEN, a, b, 2)


# ---------------------------------------------------------------
# HUD
# ---------------------------------------------------------------
def draw_hud(surface, state, my_status):
    """체력·골드·타이머·남은 몬스터 같은 화면 위 정보."""
    # TODO: 골드, 타이머, 스킬 쿨다운
    base_hp, base_max = state.get("base", [0, 0])
    text = f"거점 {_fmt(base_hp)}/{base_max}    몬스터 {len(state.get('monsters', []))}"
    hp_by_id = {m[0]: m[4] for m in state.get("monsters", [])}
    for boss in state.get("bosses", []):
        if boss["id"] in hp_by_id:
            name = boss.get("name") or L.look(boss["kind"])[2]
            text += f"    {name} {_fmt(hp_by_id[boss['id']])}/{_fmt(boss['max_hp'])}"
    pygame.draw.rect(surface, S.BLACK, (0, 0, surface.get_width(), 24))
    draw_text(surface, text, (8, 3), 14, S.WHITE)


# ---------------------------------------------------------------
# 이펙트 (event 메시지)
# ---------------------------------------------------------------
class Effects:
    """event 메시지를 받아 잠깐 보여주는 연출 모음"""

    def __init__(self):
        self.items = []  # [종류, 남은 시간, 전체 시간, 데이터]

    def add_event(self, msg):
        k = msg.get("kind")
        if k == P.EV_DAMAGE:
            color = L.DAMAGE_COLORS.get(msg["target"], S.WHITE)
            self._text(msg["x"], msg["y"], f"-{_fmt(msg['amount'])}", color)
        elif k == P.EV_EXPLOSION:
            color = L.EXPLOSION_COLORS.get(msg["src"], S.RED)
            self.items.append(["ring", 0.35, 0.35, (msg["x"], msg["y"], msg["r"], color)])
        elif k == P.EV_SNIPER:
            color = YELLOW if msg["blocked"] else S.RED
            self.items.append(["line", 0.15, 0.15, (msg["sx"], msg["sy"], msg["ex"], msg["ey"], color)])
        elif k == P.EV_MONSTER_DEATH:
            self.items.append(["death", L.DEATH_ANIM_TIME, L.DEATH_ANIM_TIME,
                               (msg["x"], msg["y"], msg["mkind"])])  # fmt: skip
        elif k == P.EV_NOTICE:
            text, color = L.NOTICE_TEXT.get(msg["code"], (msg["code"], S.WHITE))
            self._text(msg["x"], msg["y"] - 0.4, text, color)

    def _text(self, x, y, text, color):
        self.items.append(["text", 0.8, 0.8, [x, y, text, color]])

    def update(self, dt):
        for it in self.items:
            it[1] -= dt
            if it[0] == "text":
                it[3][1] -= 0.75 * dt  # 위로 떠오름 (초당 0.75타일)
        self.items = [it for it in self.items if it[1] > 0]

    def draw(self, surface):
        for kind, t, t0, d in self.items:
            k = t / t0  # 1 -> 0
            if kind == "ring":
                x, y, r, color = d
                pygame.draw.circle(surface, color, world_to_screen(x, y), int(px(r) * (1.1 - 0.1 * k)),
                                   max(1, int(4 * k)))  # fmt: skip
            elif kind == "line":
                sx, sy, ex, ey, color = d
                pygame.draw.line(surface, color, world_to_screen(sx, sy), world_to_screen(ex, ey), 2)
            elif kind == "death":
                x, y, mkind = d
                color, radius = L.look(mkind)[:2]
                dark = tuple(int(c * 0.4 + 60) for c in color)
                pygame.draw.circle(surface, dark, world_to_screen(x, y), max(2, int(px(radius) * k)))
            else:
                x, y, text, color = d
                img = font(12).render(text, True, color)
                surface.blit(img, img.get_rect(center=world_to_screen(x, y)))
