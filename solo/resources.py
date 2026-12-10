# 몬스터 스프라이트 불러오기 (TEAM_PROMPT 규칙: 파일이 없으면 None -> 도형으로 대신 그림)
# 에셋: assets/images/monsters/zombies (형식은 그 폴더의 README.txt)
#   몸 시트: 시트 한 장 = 동작 하나, 4줄(아래/위/왼쪽/오른쪽), 가로로 프레임. 프레임 가로:세로 = 10:11
#           피격 실루엣은 같은 폴더의 hit_flash/<이름>_flash.png
#   이펙트: 한 줄짜리 가로 시트 (프레임 수는 부르는 쪽이 알려 줌)
#   원본 도트는 1타일 = 40px 기준
import os

import pygame

import config as S

SRC_TILE = 40 #에셋 1타일 픽셀
BODY_SCALE = S.MONSTER_SPRITE_SCALE #몸·그림자 계열 (플레이어와 같은 배율)
EFFECT_SCALE = S.TILE / SRC_TILE #범위 이펙트 (판정 크기와 맞게 타일 비율)
ROWS = 4

ROOT = str(S.UI_IMAGES / "monsters" / "zombies") if (S.UI_IMAGES / "monsters" / "zombies").is_dir() else None
_cache = {}


def _load(path):
    #ROOT 기준 경로의 그림 (없으면 None)
    full = os.path.join(ROOT, path) if ROOT else None
    if full and os.path.exists(full):
        return pygame.image.load(full).convert_alpha()
    return None


def _scale(img, k):
    #도트가 흐려지지 않게 가장 가까운 픽셀로 키움
    w, h = img.get_size()
    return pygame.transform.scale(img, (max(1, round(w * k)), max(1, round(h * k))))


def flash_path(path):
    #'폴더/이름.png' -> '폴더/hit_flash/이름_flash.png'
    folder, name = os.path.split(path)
    return os.path.join(folder, "hit_flash", name[:-4] + "_flash.png")


def sheet(path):
    #몸 시트 -> [줄][프레임] 키운 그림 (파일이 없으면 None)
    key = ("sheet", path)
    if key not in _cache:
        out = None
        img = _load(path)
        if img is not None:
            w, h = img.get_size()
            fh = h // ROWS
            fw = round(fh * 10 / 11)
            n = max(1, w // fw)
            out = [[_scale(img.subsurface((i * fw, r * fh, fw, fh)), BODY_SCALE) for i in range(n)]
                   for r in range(ROWS)]
        _cache[key] = out
    return _cache[key]


def body(path, row, i, loop=False):
    #몸 시트의 row줄 i번 프레임. loop면 끝에서 처음으로, 아니면 마지막 프레임 유지
    sh = sheet(path)
    if sh is None:
        return None
    fr = sh[row]
    i = int(i)
    return fr[i % len(fr)] if loop else fr[min(max(i, 0), len(fr) - 1)]


def count(path):
    #몸 시트 한 줄의 프레임 수 (파일이 없으면 1)
    sh = sheet(path)
    return len(sh[0]) if sh else 1


def foot(path):
    #프레임 가운데에서 발(불투명 영역 아래 끝)까지의 거리 (화면 픽셀). 그림자 놓을 자리
    key = ("foot", path)
    if key not in _cache:
        fr = body(path, 0, 0)
        _cache[key] = fr.get_bounding_rect().bottom - fr.get_height() / 2 if fr else 0
    return _cache[key]


def effect(path, i, frames, body_scale=False, loop=False):
    #가로 한 줄 이펙트 시트의 i번 프레임. body_scale이면 몸과 같은 배율 (구덩이·장갑판 파편)
    key = ("effect", path, frames, body_scale)
    if key not in _cache:
        out = None
        img = _load(path)
        if img is not None:
            w, h = img.get_size()
            fw = w // frames
            k = BODY_SCALE if body_scale else EFFECT_SCALE
            out = [_scale(img.subsurface((j * fw, 0, fw, h)), k) for j in range(frames)]
        _cache[key] = out
    fr = _cache[key]
    if fr is None:
        return None
    i = int(i)
    return fr[i % len(fr)] if loop else fr[min(max(i, 0), len(fr) - 1)]


def image(path):
    #한 장짜리 그림 (그림자). 원본 크기 그대로 (UI가 플레이어 그림자를 키우지 않는 것과 같게)
    key = ("image", path)
    if key not in _cache:
        _cache[key] = _load(path)
    return _cache[key]
