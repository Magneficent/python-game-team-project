# 몬스터 스프라이트 불러오기 (TEAM_PROMPT 규칙: 파일이 없으면 None -> 도형으로 대신 그림)
# 시트 한 장 = 가로로 15프레임, 원본 1타일 = 200px
import os
import sys

import pygame

import config as C

SRC_TILE = 200 #에셋 1타일 픽셀
SCALE = C.TILE / SRC_TILE
FRAMES = 15


def _roots():
    #에셋 폴더 후보: exe 안 -> 이 폴더의 assets -> 원래 프로젝트의 client/assets
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    base = getattr(sys, "_MEIPASS", None)
    if base:
        out.append(os.path.join(base, "assets", "images", "monsters"))
    out.append(os.path.join(here, "assets", "images", "monsters"))
    out.append(os.path.join(here, "..", "client", "assets", "images", "monsters"))
    return out


ROOT = next((r for r in _roots() if os.path.isdir(r)), None)
_sheets = {}


def frames(path, zoom=1.0):
    #시트 경로(monsters 폴더 기준) -> 줄인 프레임 리스트. 파일이 없으면 None
    key = (path, zoom)
    if key not in _sheets:
        fr = None
        full = os.path.join(ROOT, path) if ROOT else None
        if full and os.path.exists(full):
            img = pygame.image.load(full).convert_alpha()
            w, h = img.get_size()
            n = FRAMES if w % FRAMES == 0 else 1
            fw = w // n
            size = (max(1, round(fw * SCALE * zoom)), max(1, round(h * SCALE * zoom)))
            fr = [pygame.transform.smoothscale(img.subsurface((i * fw, 0, fw, h)), size) for i in range(n)]
        _sheets[key] = fr
    return _sheets[key]


def frame(path, i, zoom=1.0):
    #i번 프레임 (범위를 넘으면 처음/마지막 프레임). 파일이 없으면 None
    fr = frames(path, zoom)
    if fr is None:
        return None
    return fr[min(max(int(i), 0), len(fr) - 1)]
