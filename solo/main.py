import logging
import os
import sys
from functools import lru_cache
from io import BytesIO
from math import ceil, cos, exp, isfinite, radians, sin
from pathlib import Path

import pygame

if __package__:
    from . import config as S
    #[AI: Claude] 시작
    # [수정] 공용 이동 함수(move_player)를 쓰려고 logic을 불러옴
    from . import logic as L
    #[AI] 끝
    #[AI: Claude] 시작
    # 몬스터 그리기·소리
    from . import monster_draw as MD
    from . import monster_sound as MS
    #[AI] 끝
else:
    import config as S
    #[AI: Claude] 시작
    import logic as L
    #[AI] 끝
    #[AI: Claude] 시작
    import monster_draw as MD
    import monster_sound as MS
    #[AI] 끝

INK, MUTED, OLIVE = S.INK, S.MUTED, S.OLIVE
GOLD = S.GOLD


#[AI: ChatGPT] 시작
def preview_weapon(key):
    # 플레이어에게 표시할 무기 스프라이트만 찾습니다.
    sprite = S.PREVIEW_WEAPON_SPRITES.get(key)
    if sprite:
        return {"sprite": sprite}
    return None
#[AI] 끝


# 공용 그림·버튼·모달·사운드 처리

# 효과음별 마지막 재생 시간을 기록합니다.
_last_played = {}
_volume_gain = 1.0
# 공용 UI에서 사용할 _music_track 값을 정합니다.
_music_track = None
_music_gain = 0.45



#[AI: ChatGPT] 시작
def viewport(size):
    # 창에 들어가는 비율 고정 논리 화면 영역을 반환합니다.
    return pygame.Rect((0, 0), S.UI_SIZE).fit(pygame.Rect((0, 0), size))
#[AI] 끝

#마우스 좌표 변환
def logical_position(position):
    # 창에 여백이 생기면 여백을 뺀 뒤, 마우스 좌표를 고정 UI 해상도로 환산합니다.
    window_size = pygame.display.get_window_size()
    rect = viewport(window_size)

    x = position[0]
    y = position[1]

    x = x - rect.x
    y = y - rect.y

    width = max(1, rect.width)
    height = max(1, rect.height)

    x = x * S.UI_SIZE[0] // width
    y = y * S.UI_SIZE[1] // height

    return (x, y)


# 현재 포인터를 UI와 카메라가 공유하는 좌표계로 반환합니다.
def pointer_position():
    return logical_position(pygame.mouse.get_pos())


#[AI: ChatGPT] 시작
@lru_cache(maxsize=1)
def korean_font_path():
    # 한글 글리프가 있는 에셋 또는 시스템 글꼴 경로를 반환합니다.
    candidates = sorted(S.UI_FONTS.glob("*.ttf"))
    candidates.extend(sorted(S.UI_FONTS.glob("*.otf")))
    candidates.append(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/malgun.ttf")
    for name in ("malgungothic", "notosanscjkkr", "notosanskr", "nanumgothic",
                 "applesdgothicneo", "applegothic", "unDotum"):
        match = pygame.font.match_font(name)
        if match:
            candidates.append(Path(match))
    for path in candidates:
        if path.is_file() and all(pygame.font.Font(str(path), 20).metrics("한글캐릭터멀티플레이")):
            return str(path)
    logging.warning("한글 글꼴을 찾을 수 없습니다: %s", S.UI_FONTS)
    return None
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=64)
def font(size, mono=False, bold=False, styled=False):
    # 크기 size와 고정폭·굵기·원본 스타일 옵션에 맞는 글꼴을 반환합니다.
    if styled and size <= 18:
        pixels = size + 3
    else:
        pixels = size
    if mono:
        return pygame.font.SysFont("consolas,dejavusansmono,monospace", pixels, bold=bold)
    face = pygame.font.Font(korean_font_path(), pixels)
    face.set_bold(bold)
    return face
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=256)
def _text_image(text, size, color, mono, bold, styled):
    # 문자열과 글꼴 옵션으로 렌더링한 텍스트 표면을 반환합니다.
    return font(size, mono, bold, styled).render(text, True, color)
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_text(surface, text, pos, size=24, color=S.WHITE, center=False, *,
              anchor=None, mono=False, bold=False, styled=False):
    # surface의 pos에 문구를 그립니다. 크기·색·정렬·글꼴을 지정할 수 있으며 반환값은 없습니다.
    image = _text_image(str(text), size, tuple(color), mono, bold, styled)
    rect = image.get_rect()

    # anchor가 있으면 midright처럼 지정한 사각형 기준점을 pos에 맞춥니다.
    if anchor:
        setattr(rect, anchor, pos)
    elif center:
        rect.center = pos
    else:
        rect.topleft = pos

    surface.blit(image, rect)
    
#[AI] 끝


#[AI: ChatGPT] 시작
def wrap_text(text, size, width):
    # 크기 size의 원본 글꼴로 너비 width에 맞게 문구를 나눈 줄 목록을 반환합니다.
    lines = []
    line = ""
    face = font(size, styled=True)
    for word in text.split():
        if line:
            candidate = f'{line} {word}'
        else:
            candidate = word
        if line and face.size(candidate)[0] > width:
            lines.append(line)
            candidate = word
        line = candidate
    lines.append(line)
    return lines
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=128)
def load_png(name):
    # 이미지 루트 기준 확장자 없는 name의 PNG를 반환하고 로드 실패는 기록합니다.
    path = S.UI_IMAGES / f"{name}.png"
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (OSError, pygame.error) as error:
        logging.error("UI 이미지 로드 실패 (%s): %s", path, error)
        return None
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=256)
def ui_image(name, size, mode="stretch"):
    # PNG name을 size로 조정해 반환합니다. mode는 늘리기, 비율 유지(fit), 채우기(cover)입니다.
    image = load_png(name)
    if image is None:
        return None
    if mode == "fit":
        size = image.get_rect().fit(pygame.Rect((0, 0), size)).size
    elif mode == "cover":
        width, height = image.get_size()
        scale = max(size[0] / width, size[1] / height)
        size = ceil(width * scale), ceil(height * scale)
    if image.get_size() == size:
        return image
    # 얇은 구분선은 단순 배율 변환으로 안전하게 그립니다.
    if min(size) <= 2 or min(image.get_size()) <= 2:
        return pygame.transform.scale(image, size)
    return pygame.transform.smoothscale(image, size)
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=24)
def basic_skill_icon(skill, size):
    # 스프라이트 시트에서 기술 하나를 골라 화면 크기에 맞춥니다.
    if skill not in S.BASIC_SKILL_ICON_ORDER:
        return None
    # 공용 UI에서 사용할 index 값을 정합니다.
    index = S.BASIC_SKILL_ICON_ORDER.index(skill)
    atlas = "hud/basic_skill_icons"
    columns, rows = 4, 2
    if skill in ("grenade", "swap"):
        atlas = "hud/assault_skill_icons"
        columns, rows = 2, 1
    sheet = load_png(atlas)
    if sheet is None:
        return None
    # 스킬 아이콘 번호를 시트의 행과 열로 바꿉니다.
    row = index // columns
    column = index % columns
    width, height = sheet.get_size()
    left, right = column * width // columns, (column + 1) * width // columns
    top, bottom = row * height // rows, (row + 1) * height // rows
    tile = sheet.subsurface((left, top, right - left, bottom - top))
    bounds = tile.get_bounding_rect(min_alpha=32)
    if not bounds:
        return None
    fitted = bounds.fit(pygame.Rect((0, 0), size))
    return pygame.transform.smoothscale(tile.subsurface(bounds), fitted.size)
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_image(surface, name, rect, mode="stretch", opacity=255):
    # surface의 rect 중심에 PNG name을 그립니다. mode와 불투명도를 지정하며 반환값은 없습니다.
    rect = pygame.Rect(rect)
    image = ui_image(name, rect.size, mode)
    if image is not None:
        if opacity != 255:
            image = image.copy()
            image.set_alpha(opacity)
        surface.blit(image, image.get_rect(center=rect.center))
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=16)
def _sound(name):
    # name에 해당하는 WAV 효과음을 반환합니다. 읽지 못하면 경고를 기록하고 None을 반환합니다.
    try:
        effect = pygame.mixer.Sound(str(S.UI_SOUNDS / f"{name}.wav"))
        effect.set_volume(S.SOUND_VOLUME)
        return effect
    except (OSError, pygame.error) as error:
        logging.warning("UI 효과음 로드 실패 (%s): %s", name, error)
        return None
#[AI] 끝

 
# 믹서가 초기화된 경우 name의 효과음을 재생합니다. 연속 재생을 제한하며 반환값은 없습니다.
def play_sound(name):
    if _volume_gain == 0:
        return

    if not pygame.mixer.get_init():
        return

    now = pygame.time.get_ticks()
    last_time = _last_played.get(name, -1000)

    
    # 같은 효과음이 65ms 안에 다시 요청되면 겹쳐 재생하지 않습니다.
    if now - last_time < 65:
        return

    effect = _sound(name)

    if effect is None:
        return

    channel = effect.play()

    if channel is not None:
        channel.set_volume(_volume_gain)

    _last_played[name] = now



def apply_sound_preferences(values):
    # 이미 재생 중인 효과음과 이후 재생에 동일한 볼륨과 음소거를 적용합니다.
    global _volume_gain
    # 공용 UI의 현재 상태를 이 코드에서 적용합니다.
    global _music_gain
    
    if values["muted"]:
        _volume_gain = 0
        _music_gain = 0
    else:
        master = values["master_volume"]
        effects = values["effects_volume"]
        music = values["music_volume"]

        _volume_gain = master * effects / 10000
        _music_gain = master * music / 10000
            
    #[AI: ChatGPT] 시작
    if pygame.mixer.get_init():
        for index in range(pygame.mixer.get_num_channels()):
            pygame.mixer.Channel(index).set_volume(_volume_gain)
        # 공용 UI의 현재 상태를 이 코드에서 적용합니다.
        set_music_volume(_music_track)
    #[AI] 끝


#[AI: ChatGPT] 시작
def set_music_volume(track):
    # 메인 메뉴 곡을 다른 배경음보다 작게 재생합니다.
    # 설정 60%에서 이전 20%와 같은 배경음 세기를 적용합니다.
    volume = _music_gain / 3
    if track == "menu":
        volume *= 0.65
    pygame.mixer.music.set_volume(volume)
#[AI] 끝


#[AI: ChatGPT] 시작
def play_music(track):
    # 장면이 바뀔 때만 곡을 교체하고 끝까지 반복 재생합니다.
    global _music_track
    if not pygame.mixer.get_init():
        return
    #[AI: ChatGPT] 시작
    if track is None:
        pygame.mixer.music.stop()
        _music_track = None
        return
    #[AI] 끝
    if track == _music_track and pygame.mixer.music.get_busy():
        return
    #[AI: ChatGPT] 시작
    # 스토리 음원이 빠져 있으면 이전 곡을 정지하고 무음으로 재생합니다.
    if track in ("intro", "ending"):
        pygame.mixer.music.stop()
        _music_track = None
        path = S.MUSIC_SOUNDS / f"{track}.ogg"
        # 컷신 MP3가 있으면 먼저 사용하고, 없으면 기존 OGG를 사용합니다.
        mp3 = S.MUSIC_SOUNDS / f"{track}.mp3"
        if mp3.is_file():
            path = mp3
        if path.is_file():
            try:
                # Ogg 컨테이너의 코덱을 확인해 Opus와 Vorbis 음원을 모두 지원합니다.
                audio = b""
                if path.suffix == ".ogg":
                    audio = path.read_bytes()
                if audio[28:36] == b"OpusHead":
                    pygame.mixer.music.load(BytesIO(audio), "opus")
                else:
                    pygame.mixer.music.load(str(path))
                set_music_volume(track)
                pygame.mixer.music.play(-1, fade_ms=220)
                _music_track = track
            except (OSError, pygame.error) as error:
                logging.warning("스토리 배경음 로드 실패 (%s): %s", track, error)
        return
    #[AI] 끝
    try:
        # MP3를 우선 사용하고 기존 WAV도 그대로 재생할 수 있게 합니다.
        path = S.MUSIC_SOUNDS / f"{track}.mp3"
        if not path.is_file():
            path = S.MUSIC_SOUNDS / f"{track}.wav"
        pygame.mixer.music.load(str(path))
        set_music_volume(track)
        #[AI] 끝
        pygame.mixer.music.play(-1)
        _music_track = track
    #[AI: ChatGPT] 시작
    except (OSError, pygame.error) as error:
        logging.warning("배경음 로드 실패 (%s): %s", track, error)
#[AI] 끝


class Button:
    # 기존 일반 버튼과 원본 UI의 이미지 버튼을 모두 지원합니다.

    #[AI: ChatGPT] 시작
    def __init__(self, rect, text, on_click, *, skin=None, accent=False,
                 enabled=True, role=None, click_args=()):
        # 배치 rect, 문구 text, 클릭 콜백을 설정합니다. PNG 스킨과 직업 표시 옵션을 받을 수 있습니다.
        self.rect = pygame.Rect(rect)
        self.text = text
        self.on_click = on_click
        self.click_args = click_args  # 클릭 함수에 전달할 값의 튜플
        self.skin = skin
        self.accent = accent
        self.enabled = enabled
        self.role = role
        # 현재 배율과 보간에 사용할 시작·목표 배율 및 경과 시간
        self.scale = 1.0
        self.start = 1.0
        self.target = 1.0

        self.elapsed = 0.0
        self.rebound = 0.0

        self.hovered = False
        self.pressed = False
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def scaled_rect(self):
        # 현재 배율과 직업 카드의 호버 오프셋을 적용한 사각형을 반환합니다.
        width = round(self.rect.width * self.scale)
        height = round(self.rect.height * self.scale)

        x = self.rect.centerx - width // 2
        y = self.rect.centery - height // 2

        if self.role and self.hovered:
            y += 4

        return pygame.Rect(x, y, width, height)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def image_rect(self):
        # 버튼 이미지가 실제로 그려지는 사각형을 반환합니다.
        if not self.skin:
            return self.rect
        rect = self.scaled_rect()
        if self.role and self.hovered:
            return rect.inflate(0, 6).move(0, -2)
        return rect
    #[AI] 끝

    # 현재 표시된 버튼 사각형을 기준으로 입력을 판정합니다.
    def contains(self, pos):
        rect = self.image_rect()

        x = pos[0]
        y = pos[1]

        if rect.left <= x < rect.right:
            if rect.top <= y < rect.bottom:
                return True

        return False

    #[AI: ChatGPT] 시작
    def handle_event(self, event):
        # Pygame event를 처리하고 클릭 콜백을 실행했으면 True를 반환합니다.
        # 현재 입력 이벤트의 종류를 확인합니다.
        if event.type == pygame.WINDOWFOCUSLOST:
            self.pressed = self.hovered = False
        if event.type not in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) or event.button != 1:
            return False
        inside = self.enabled and self.contains(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.skin:
                self.pressed = inside
                if inside:
                    self.rebound = 0.0
                    play_sound("click")
                return False
            activate = inside
        else:
            activate = self.skin and self.pressed and inside
            self.pressed = False
        if activate:
            self.rebound = S.BUTTON_DURATION
            self.on_click(*self.click_args)
            return True
        return False
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def update(self, mouse_pos, dt):
        # 좌표 mouse_pos와 경과 시간 dt(초)로 호버·눌림·복귀를 갱신합니다. 반환값은 없습니다.
        hovered = self.enabled and self.contains(mouse_pos)
        if hovered and not self.hovered:
            play_sound("hover")
        self.hovered = hovered
        if self.pressed and hovered:
            target = S.BUTTON_PRESSED
        elif self.rebound > 0:
            target = S.BUTTON_REBOUND
        # 마우스가 올라간 상태 조건을 확인하고 해당할 때만 다음 동작을 실행합니다.
        elif not hovered:
            target = 1.0
        elif self.role:
            target = 1.08
        else:
            target = S.BUTTON_HOVER
        if target != self.target:
            self.start = self.scale
            self.target = target
            self.elapsed = 0.0
        self.elapsed += dt

        progress = self.elapsed / S.BUTTON_DURATION

        if progress > 1.0:
            progress = 1.0

        difference = target - self.start
        animation = 1 - (1 - progress) ** 3

        self.scale = self.start + difference * animation
        # 클릭 확대 시간은 프레임마다 줄어들고, 0이 되면 평소 크기로 돌아갑니다.
        self.rebound = max(0.0, self.rebound - dt)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw(self, surface, selected=False):
        # surface에 버튼을 그립니다. selected는 직업 선택 강조에 사용하며 반환값은 없습니다.
        if not self.skin:
            hover = self.enabled and self.rect.collidepoint(pointer_position())
            color = S.GRAY
            if hover:
                color = S.BLUE
            pygame.draw.rect(surface, color, self.rect, border_radius=8)
            draw_text(surface, self.text, self.rect.center, 24, center=True)
            return

        rect = self.scaled_rect()
        # 이미지 영역에 사용할 값을 정합니다.
        image_rect = self.image_rect()
        draw_image(surface, f"{self.skin}_{self.image_state(selected)}", image_rect)
        if selected or self.accent:
            draw_image(surface, "common/selection", image_rect)
        if self.role:
            self._draw_role(surface, rect, self.enabled and (selected or self.hovered))
        else:
            color = MUTED
            if self.enabled:
                color = INK
            draw_text(surface, self.text, rect.center, 20, color,
                      center=True, bold=True, styled=True)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def image_state(self, selected=False):
        # 버튼 상태에 대응하는 PNG 접미사를 반환합니다.
        if not self.enabled:
            return "disabled"
        if self.pressed and self.hovered:
            return "pressed"
        if selected:
            return "selected"
        if self.hovered:
            return 'hover'
        # 현재 처리에서 계산한 결과를 호출한 곳으로 돌려줍니다.
        return 'normal'
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def _draw_role(self, surface, rect, highlighted):
        # surface의 rect에 직업 문구와 표식을 그립니다. highlighted가 참이면 강조하며 반환값은 없습니다.
        if self.hovered:
            content_offset = -4
        else:
            content_offset = 0
        emblem = pygame.Rect(0, 0, 52, 52)
        emblem.center = rect.left + 36, rect.centery + content_offset
        draw_image(surface, f"character_select/{self.role}_emblem", emblem)
        name_area = rect.copy()
        name_area.left = rect.left + 68
        name_area.width = rect.right - name_area.left - 16
        x, y = name_area.center
        name_pos = (x - 5, y - 4 + content_offset)
        size = round(rect.height * 0.46)
        draw_text(surface, self.text, (name_pos[0] + 1, name_pos[1] + 2), size,
                  (10, 12, 13), center=True, bold=True)
        color = INK
        if highlighted:
            color = OLIVE
        draw_text(surface, self.text, name_pos, size, color,
                  center=True, bold=True)
        if highlighted:
            draw_image(surface, "common/accent", (x - 44, rect.bottom - 1, 88, 3))
    #[AI] 끝


#[AI: ChatGPT] 시작
class Modal:
    # 상점과 증강 화면에서 공유하는 PNG 오버레이 전환입니다.

    def __init__(self):
        # 패널이 닫힌 상태에서 애니메이션을 준비합니다.
        self.config = S.UI_LAYOUT["modal"]
        self.open = False
        self.progress = 0.0
        self.canvas = pygame.Surface(S.UI_SIZE, pygame.SRCALPHA)

    @property
    def visible(self):
        # 열리는 중이거나 닫히는 중에도 모달이 입력을 차단합니다.
        return self.open or self.progress > 0

    @property
    def ready(self):
        # 패널이 제자리에 도착했을 때 버튼 입력을 허용합니다.
        return self.open and self.progress >= 1

    def update(self, dt):
        # 열림 방향으로 페이드 진행률을 갱신합니다.
        step = dt / self.config["duration"]
        
        if self.open:
            self.progress += step
        else:
            self.progress -= step
            
        if self.progress < 0.0:
            self.progress = 0.0
        elif self.progress > 1.0:
            self.progress = 1.0

    def draw(self, surface, rect, draw_content):
        # 패널 전체에 원본 확대 및 투명도 효과를 적용합니다.
        if not self.progress:
            return
        eased = 1 - (1 - self.progress) ** 3
        draw_image(surface, "common/overlay", surface.get_rect(),
                   opacity=round(eased * self.config["opacity"]))
        self.canvas.fill((0, 0, 0, 0))
        draw_content(self.canvas)
        # 카드 호버처럼 패널 바깥으로 튀어나오는 부분도 함께 합성합니다.
        if eased == 1:
            surface.blit(self.canvas, (0, 0))
            return
        scale = self.config["start_scale"] + (1 - self.config["start_scale"]) * eased
        width = round(S.UI_SIZE[0] * scale)
        height = round(S.UI_SIZE[1] * scale)
        image = pygame.transform.smoothscale(self.canvas, (width, height))
        image.set_alpha(round(eased * 255))
        origin = pygame.Vector2(rect.center) * (1 - scale)
        surface.blit(image, (round(origin.x), round(origin.y)))
#[AI] 끝


#[AI: ChatGPT] 시작
class ModalMenu:
    # PNG 패널과 이미지 버튼을 쓰는 일시정지·설정 메뉴입니다.

    # 하위 메뉴에서 별도로 지정하지 않았을 때 사용할 기본 PNG입니다.
    panel_image = "pause/background"

    def __init__(self, rect, title, layout=None):
        # 공유 페이드와 패널 배치, 제목을 준비합니다.
        self.modal = Modal()
        self.rect = pygame.Rect(rect)
        self.title = title
        # 메뉴별 제목의 위치와 크기를 설정에서 읽습니다.
        self.title_y = 76
        self.title_size = 34
        if layout is not None:
            self.title_y = layout["title_y"]
            self.title_size = layout["title_size"]
            self.panel_image = layout["panel_image"]
        self.buttons = []

    def show(self):
        # 패널을 열고 기존 확인음을 재생합니다.
        self.modal.open = True
        play_sound("confirm")

    def close(self):
        # 버튼 누름을 초기화하고 패널을 페이드아웃합니다.
        if self.modal.open:
            self.modal.open = False
            for button in self.buttons:
                button.pressed = False
            play_sound("back")

    def handle_event(self, event):
        # ESC 또는 활성 버튼 입력을 현재 메뉴에만 전달합니다.
        # 현재 입력 이벤트의 종류를 확인합니다.
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
        elif self.modal.ready:
            for button in self.buttons:
                if button.handle_event(event):
                    break

    def update(self, dt, active=True):
        # 페이드와 버튼 애니메이션을 갱신하고 가려진 버튼의 호버를 해제합니다.
        self.modal.update(dt)
        if active and self.modal.ready:
            pointer = pointer_position()
        else:
            pointer = (-1, -1)
        if self.modal.visible:
            for button in self.buttons:
                button.update(pointer, dt)

    def draw(self, surface):
        # 게임 또는 메뉴 위에 PNG 패널을 합성합니다.
        # 공용 UI의 현재 상태를 이 코드에서 적용합니다.
        self.modal.draw(surface, self.rect, self.draw_content)

    def draw_content(self, surface):
        # 페이드가 적용될 캔버스에 패널, 제목, 버튼을 그립니다.
        draw_image(surface, self.panel_image, self.rect)
        draw_text(surface, self.title, (self.rect.centerx, self.rect.top + self.title_y), self.title_size,
                  INK, center=True, bold=True, styled=True)
        for button in self.buttons:
            button.draw(surface)
#[AI] 끝


#[AI: ChatGPT] 시작
class PauseMenu(ModalMenu):
    # 원본 일시정지 PNG로 계속하기, 설정, 메인 메뉴를 제공합니다.

    # 일시정지 메뉴의 기본 PNG입니다. 실제 경로는 config의 pause에서 지정합니다.
    panel_image = "pause/pause_panel"

    def __init__(self, open_settings, return_to_menu):
        # 원본 버튼 간격을 유지하고 세 버튼을 중앙에 배치합니다.
        config = S.UI_LAYOUT["pause"]
        # 실제 화면에 표시되는 패널과 첫 버튼 좌표를 그대로 사용합니다.
        super().__init__(config["panel"], config["title"], config)
        rect = pygame.Rect(config["button"])
        spacing = config["spacing"]
        #[AI] 끝
        self.buttons = [
            Button(
                rect,
                "계속하기",
                self.close,
                skin="pause/button"
            ),
            Button(
                rect.move(0, spacing),
                "설정",
                open_settings,
                skin="pause/button"
            ),
            Button(
                rect.move(0, spacing * 2),
                "메인 메뉴로 돌아가기",
                return_to_menu,
                skin="pause/button"
            )
        ]




class SettingsMenu(ModalMenu):
    # 메인 메뉴와 일시정지 메뉴가 공유하는 화면·사운드 설정입니다.

    panel_image = "pause/pause_panel"
    
    #[AI: ChatGPT] 시작
    def __init__(self, app):
        # 사용자 설정과 볼륨 슬라이더, 모드 전환 버튼을 연결합니다.
        self.config = S.UI_LAYOUT["settings"]
        super().__init__(self.config["panel"], self.config["title"], self.config)
        self.app = app
        # 트랙보다 넓은 세로 입력 범위로 손잡이와 트랙을 함께 잡습니다.
        self.sliders = (
            ("master_volume", "전체 볼륨", pygame.Rect(self.config["master_volume"])),
            ("effects_volume", "효과음 볼륨", pygame.Rect(self.config["effects_volume"])),
            ("music_volume", "배경음 볼륨", pygame.Rect(self.config["music_volume"])),
        )
        self.drag = None
        # 설정 버튼마다 클릭 시 호출할 함수를 연결합니다.
        self.mute = Button(self.config["mute"], "", self.toggle_mute, skin="pause/button")
        self.display = Button(self.config["display"], "", self.toggle_display, skin="pause/button")
        self.buttons = [self.mute, self.display,
                        Button(self.config["back"], "뒤로 가기", self.close, skin="pause/button")]
        self.status = ""

    
    def show(self):
        # 공유 설정 패널을 열고 이전 작업 메시지를 지웁니다.
        self.status = ""
        super().show()

    def close(self):
        # 드래그를 끝내고 이전 화면으로 돌아갑니다.
        self.finish_drag()
        super().close()

    def toggle_mute(self):
        # 현재 실행 중인 게임에 음소거를 즉시 적용합니다.
        self.app.preferences["muted"] = not self.app.preferences["muted"]
        apply_sound_preferences(self.app.preferences)

    def toggle_display(self):
        # 현재 실행 중인 게임의 창 모드를 바꿉니다.
        if self.app.set_fullscreen(not self.app.preferences["fullscreen"]):
            self.status = ""
        else:
            self.status = "화면 모드를 변경할 수 없습니다."

    def slide(self, x):
        # 마우스 x좌표를 0~100 사이의 볼륨으로 변환하여 즉시 적용합니다.
        key, rect = self.drag
        distance = x - rect.left
        width = rect.width - 1
        value = round(distance / width * 100)
        if value < 0:
            value = 0
        elif value > 100:
            value = 100
        self.app.preferences[key] = value
        apply_sound_preferences(self.app.preferences)

    def finish_drag(self):
        # 슬라이더 드래그 상태를 해제합니다.
        self.drag = None

    def handle_event(self, event):
        # 설정의 슬라이더 드래그를 우선 소비하고 나머지는 공통 메뉴에 전달합니다.
        if event.type == pygame.WINDOWFOCUSLOST:
            self.finish_drag()
        if self.modal.ready:
            if self.drag and event.type == pygame.MOUSEMOTION:
                self.slide(event.pos[0])
                return
            if self.drag and event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.slide(event.pos[0])
                self.finish_drag()
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for key, _, rect in self.sliders:
                    if rect.collidepoint(event.pos):
                        self.drag = key, rect
                        self.slide(event.pos[0])
                        play_sound("click")
                        return
        super().handle_event(event)

    def draw_content(self, surface):
        # 원본 패널·버튼 PNG와 슬라이더 PNG에 현재 설정을 표시합니다.
        values = self.app.preferences
        if values['muted']:
            self.mute.text = '음소거  켜짐'
        else:
            self.mute.text = '음소거  꺼짐'
        if values['fullscreen']:
            mode = '전체 화면'
        else:
            mode = '창 모드'
        self.display.text = f"화면 모드  {mode}"
        super().draw_content(surface)
        layout = self.config
        for key, label, rect in self.sliders:
            value = values[key]
            # 슬라이더 이름과 값은 입력 영역의 위쪽에 표시합니다.
            label_y = rect.top + layout["label_offset"]
            draw_text(surface, label, (rect.left, label_y), layout["label_size"], INK, bold=True)
            draw_text(surface, f"{value}%", (rect.right, label_y), layout["label_size"], OLIVE, anchor="topright")
            track_height = layout["track_height"]
            track = pygame.Rect(rect.left, rect.centery - track_height // 2, rect.width, track_height)
            draw_image(surface, "hud/exp_frame", track)
            fill = track.inflate(-layout["fill_inset"], -layout["fill_inset"])
            fill.width = round(fill.width * value / 100)
            if fill.width:
                draw_image(surface, "hud/exp_fill", fill)
            thumb_x = rect.left + round((rect.width - 1) * value / 100)
            # 현재 볼륨에 해당하는 위치에 손잡이 PNG를 그립니다.
            thumb_width, thumb_height = layout["thumb_size"]
            draw_image(surface, "settings/slider_handle",
                       (thumb_x - thumb_width // 2, rect.centery - thumb_height // 2, thumb_width, thumb_height))
        if self.status:
            draw_text(surface, self.status, (self.rect.centerx, layout["status_y"]),
                      layout["status_size"], INK, center=True)
    #[AI] 끝


# 맵 장식 데이터와 돌 표시 좌표
def stone_center(cell):
    x = cell[0]
    y = cell[1]

    pixel_x = round((x + 0.5) * S.TILE_SIZE)
    pixel_y = round((y + 0.5) * S.TILE_SIZE)

    return pixel_x, pixel_y

#[AI: ChatGPT] 시작
@lru_cache(maxsize=1)
def map_props():
    # 맵 장식의 위치와 이미지 정보를 읽습니다.
    data = S.MAP_PROPS
    props = []
    for row in data["placements"]:
        kind = row["type"]
        info = data["types"][kind]
        angle = row.get("angle", 0)
        # 거점의 중심 좌표
        base_x = S.BASE_CENTER[0] * S.TILE_SIZE
        base_y = S.BASE_CENTER[1] * S.TILE_SIZE

        # 기물의 상대적인 위치
        offset_x = row["offset"][0]
        offset_y = row["offset"][1]

        # 맵 크기에 따른 배율
        scale_x = S.MAP_ART_SCALE[0]
        scale_y = S.MAP_ART_SCALE[1]

        # 기물을 배치할 최종 위치
        x = round(base_x + offset_x * scale_x)
        y = round(base_y + offset_y * scale_y)
        width, height = row["size"]
        if not width // 2 < x < S.MAP_W * S.TILE_SIZE - width // 2:
            continue
        if not height // 2 < y < S.MAP_H * S.TILE_SIZE - height // 2:
            continue
        if abs(x - S.BASE_CENTER[0] * S.TILE_SIZE) < 150 and abs(y - S.BASE_CENTER[1] * S.TILE_SIZE) < 150:
            continue
        props.append((info["image"].removesuffix(".png"), (x, y), (width, height),
                      row.get("flip", False), angle))
    return props
#[AI] 끝


# 맵·기물·헬기·게임 HUD 그리기
TILE = S.TILE
PLAYER_FEET_Y = S.PLAYER_FEET_Y
COIN_ICON = S.COIN_ICON
MAP_BOUNDS = pygame.Rect((0, 0), S.MAP_PIXEL_SIZE)
def world_to_screen(x, y, camera=(0, 0)):
    # 서버 월드의 칸 좌표를 카메라 기준 픽셀로 변환합니다.
    #[AI: ChatGPT] 시작
    # 월드 타일 좌표에서 카메라 위치를 빼 화면 픽셀로 바꿉니다.
    return round((x - camera[0]) * TILE), round((y - camera[1]) * TILE)
    #[AI] 끝


#[AI: ChatGPT] 시작
def camera_view(position):
    # 지정한 픽셀 좌표를 따라가되 카메라를 맵 안에 유지합니다.
    view = pygame.Rect((0, 0), S.UI_SIZE)
    view.center = round(position[0]), round(position[1])
    return view.clamp(MAP_BOUNDS)
#[AI] 끝


#[AI: ChatGPT] 시작
class MapView:
    # 원본 필드와 기물을 렌더링하고 화면에 표시합니다.

    def __init__(self):
        # 고정 장식과 배치 파일의 기물 및 이미지를 준비합니다.
        self.background = ui_image("game/map/field_floor", MAP_BOUNDS.size)
        self.props = []
        # 표시 크기에 포함된 항목을 차례로 처리합니다.
        for name, position, size, flip, angle in map_props():
            self.add_prop(name, position, size, flip, angle)

    def add_prop(self, name, position, size, flip=False, angle=0):
        # 맵 장식 PNG를 배치합니다.
        sprite = ui_image(f"game/{name}", size)
        if sprite is None:
            return
        if flip:
            sprite = pygame.transform.flip(sprite, True, False)
        if angle:
            sprite = pygame.transform.rotate(sprite, angle)
        rect = sprite.get_rect(center=position)
        if MAP_BOUNDS.contains(rect):
            self.props.append((sprite, rect))

    # 좌표에 맞는 돌 이미지와 지도상의 표시 영역을 구합니다.
    def stone_sprite(self, x, y):
        # 같은 타일에서는 항상 같은 돌 이미지를 쓰도록 좌표의 합으로 종류를 고릅니다.
        kind = (x + y) % len(S.STONE_SPRITES)
        sprite = ui_image(S.STONE_SPRITES[kind], S.STONE_SIZES[kind], "fit")
        rect = sprite.get_rect(center=stone_center((x, y)))
        return sprite, rect

    def draw(self, surface, view, stones=()):
        # 현재 카메라 영역의 바닥과 기물 PNG를 그립니다.
        if self.background is not None:
            surface.blit(self.background, (0, 0), view.move(-MAP_BOUNDS.x, -MAP_BOUNDS.y))
        pad = pygame.Rect((0, 0), S.BASE_HITBOX)
        pad.center = S.HELIPAD_POSITION
        if view.colliderect(pad):
            draw_image(surface, "game/extraction/helipad", pad.move(-view.x, -view.y), "fit")
        for sprite, rect in self.props:
            if view.colliderect(rect):
                surface.blit(sprite, (rect.x - view.x, rect.y - view.y))
        for x, y, _ in stones:
            sprite, rect = self.stone_sprite(x, y)
            if view.colliderect(rect):
                surface.blit(sprite, rect.move(-view.x, -view.y))
        for rect in (
            (MAP_BOUNDS.left, MAP_BOUNDS.top, MAP_BOUNDS.width, 5),
            (MAP_BOUNDS.left, MAP_BOUNDS.bottom - 5, MAP_BOUNDS.width, 5),
            (MAP_BOUNDS.left, MAP_BOUNDS.top, 5, MAP_BOUNDS.height),
            (MAP_BOUNDS.right - 5, MAP_BOUNDS.top, 5, MAP_BOUNDS.height),
        ):
            edge = pygame.Rect(rect).clip(view)
            if edge:
                draw_image(surface, "game/border_tile", edge.move(-view.x, -view.y))
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=4)
def extraction_image(name, size):
    # 사용자 PNG를 읽고, 아직 설치되지 않았다면 임시 표시를 반환합니다.
    path = S.UI_IMAGES / "game" / "extraction" / f"{name}.png"
    if path.is_file():
        image = ui_image(f"game/extraction/{name}", size)
        if image is not None:
            return image
    image = pygame.Surface(size, pygame.SRCALPHA)
    if name == "helicopter":
        pygame.draw.polygon(image, (54, 67, 56), ((18, 60), (28, 44), (97, 46),
                                                  (123, 23), (157, 23), (146, 48),
                                                  (111, 63), (87, 82), (35, 82)))
        pygame.draw.ellipse(image, (100, 143, 147), (23, 48, 49, 27))
        pygame.draw.line(image, (30, 34, 31), (27, 90), (107, 90), 6)
    else:
        pygame.draw.rect(image, (166, 174, 157, 205), (5, 87, 170, 6), border_radius=3)
        pygame.draw.rect(image, (166, 174, 157, 205), (87, 5, 6, 170), border_radius=3)
    return image
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_helipad_status(surface, view, hp, maximum, player_rects):
    # 착륙장 바깥에서 캐릭터와 겹치지 않는 자리에 거점 체력을 표시합니다.
    x, y = S.HELIPAD_POSITION[0] - view.x, S.HELIPAD_POSITION[1] - view.y
    label = f"거점  {ceil(hp)} / {maximum}"
    width, height = font(16, bold=True).size(label)
    label_rect = pygame.Rect(0, 0, width, height)
    # 거점 바깥에 체력 문구를 놓을 수 있도록 거점 크기를 읽습니다.
    pad_width, pad_height = S.BASE_HITBOX
    vertical = pad_height // 2 + height // 2 + 8
    horizontal = pad_width // 2 + width // 2 + 8
    visible = surface.get_rect().inflate(-24, -24)
    for offset_x, offset_y in ((0, -vertical), (-horizontal, 0),
                               (horizontal, 0), (0, vertical)):
        label_rect.center = x + offset_x, y + offset_y
        if visible.contains(label_rect) and label_rect.collidelist(player_rects) == -1:
            draw_text(surface, label, label_rect.center, 16, OLIVE, center=True, bold=True)
            break
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_helicopter(surface, view, stage, elapsed):
    # 헬기 본체와 회전축을 같은 위치에 맞춰 하강·착륙·이륙을 그립니다.
    if stage not in ("landing", "landed", "departing"):
        return
    if stage == 'landing':
        height = 1 - min(1, elapsed / S.HELI_LANDING_TIME)
    elif stage == 'departing':
        height = min(1, elapsed / S.HELI_DEPART_TIME)
    else:
        height = 0
    x, y = S.HELICOPTER_LANDING[0] - view.x, S.HELICOPTER_LANDING[1] - view.y
    shadow = pygame.Surface((144, 66), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, round(110 - 75 * height)), shadow.get_rect())
    surface.blit(shadow, shadow.get_rect(center=(x, y)))
    center = (x, y - round(240 * height))
    scale = 1 + 0.45 * height
    body = pygame.transform.rotozoom(extraction_image("helicopter", (180, 110)), 0, scale)
    rotor = pygame.transform.rotozoom(extraction_image("rotor", (180, 180)), elapsed * 660, scale)
    # 회전면을 위에서 비스듬히 본 폭으로 줄이고 동체의 회전축에 맞춥니다.
    rotor_height = round(rotor.get_height() * 0.71)
    rotor = pygame.transform.smoothscale(rotor, (rotor.get_width(), rotor_height))
    rotor_center = (center[0] - round(17 * scale), center[1] - round(19 * scale))
    surface.blit(body, body.get_rect(center=center))
    rotor_rect = rotor.get_rect(center=rotor_center)
    surface.blit(rotor, rotor_rect)
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_extraction_notice(surface, in_range, landed, *, center_x=640):
    # 탈출 안내는 전용 PNG 배경을 사용하고 상태 문구는 글꼴로 그립니다.
    rect = pygame.Rect(center_x - 170, 87, 340, 48)
    name = "game/extraction/boarding_prompt"
    if (S.UI_IMAGES / f"{name}.png").is_file() and load_png(name) is not None:
        draw_image(surface, name, rect)
    else:
        draw_hud_panel(surface, rect)
    if in_range:
        # 표시 문구에 사용할 값을 정합니다.
        text = 'F - 헬리콥터 탑승'
    elif landed:
        text = '헬리콥터에 접근하세요'
    else:
        text = '탈출 헬기 도착'
    draw_text(surface, text, rect.center, 20, OLIVE, center=True, bold=True)
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=80)
#[AI: Claude] 시작
def standing_frame(character, row=0):
    # 단독 화면에서는 캐릭터의 첫 프레임을 표시합니다.
    # row = 걷기 시트의 줄 (0 아래, 1 위, 2 왼쪽, 3 오른쪽), 한 칸은 40x44
    sheet = load_png(f"game/characters/{character}_walk")
    cell = pygame.Rect(0, row * 44, 40, 44)
#[AI] 끝
    if sheet is not None and sheet.get_rect().contains(cell):
        return pygame.transform.scale(sheet.subsurface(cell), (60, 66))
    return None
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=24)
def gear_frame(character, weapon_sprite):
    # 원본 무기와 분리된 손을 손잡이가 캔버스 중심에 오도록 합성합니다.
    sheet = load_png(f"game/characters/{character}_gear")
    gear = pygame.Surface((40, 24), pygame.SRCALPHA)
    if weapon_sprite:
        replacement = load_png(weapon_sprite.removesuffix('.png'))
    else:
        replacement = None
    if sheet is not None and sheet.get_rect().contains((0, 0, 40, 20)):
        gun = sheet.subsurface((0, 0, 20, 20))
        hands = sheet.subsurface((20, 0, 20, 20))
        if replacement is not None:
            gear.blit(replacement, (10, 7))
        else:
            gear.blit(gun, (10, 7))
        gear.blit(hands, (10, 7))
    else:
        draw_image(gear, "game/characters/player_gear_fallback", (4, 0, 32, 24))
        if replacement is not None:
            gear.blit(replacement, (10, 7))
    return pygame.transform.scale(gear, (60, 36))
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_player(surface, center, character, aim, weapon=None):
    # 원본 걷기 프레임, 그림자와 무기 스프라이트를 겹쳐 그립니다.
    x, y = center
    draw_image(surface, "game/characters/player_shadow", (x - 17, y + PLAYER_FEET_Y, 34, 12))
    direction = pygame.Vector2(aim)
    weapon_sprite = None
    if weapon:
        # 맵과 HUD에서 사용할 weapon_sprite 값을 정합니다.
        weapon_sprite = weapon.get("sprite")
    gear = gear_frame(character, weapon_sprite)
    if direction.x < 0:
        gear = pygame.transform.flip(gear, False, True)
    rotated = pygame.transform.rotate(gear, -direction.as_polar()[1])
    # 위로 들수록 손잡이를 조금 더 바깥에 놓고 몸 뒤로 합성합니다.
    grip = pygame.Vector2(center) + direction * (14 + 5 * max(0, -direction.y)) * 1.5
    gear_rect = rotated.get_rect(center=(round(grip.x), round(grip.y)))
    behind = direction.y < 0
    if behind:
        surface.blit(rotated, gear_rect)
    #[AI: Claude] 시작
    # 마우스(조준) 방향을 바라봄: 가로가 더 크면 왼쪽/오른쪽, 세로가 더 크면 위/아래 줄
    if abs(direction.x) >= abs(direction.y):
        row = 3 if direction.x > 0 else 2
    else:
        row = 0 if direction.y > 0 else 1
    frame = standing_frame(character, row)
    #[AI] 끝
    if frame is None:
        draw_image(surface, "game/characters/player_fallback", (x - 30, y - 33, 60, 66))
    else:
        surface.blit(frame, frame.get_rect(center=center))
    if not behind:
        surface.blit(rotated, gear_rect)
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=3)
def merchant_idle_frame(lift):
    # 상체 높이만 바꿔 발이 같은 자리에 있는 대기 프레임을 만듭니다.
    image = load_png("game/shop/merchant")
    if image is None:
        return None
    bounds = image.get_bounding_rect(min_alpha=32)
    if not bounds:
        return None
    size = bounds.fit(pygame.Rect(0, 0, 44, 58)).size
    sprite = pygame.transform.smoothscale(image.subsurface(bounds), size)
    if lift == 0:
        return sprite
    width, height = size
    waist = height * 2 // 3
    upper = sprite.subsurface((0, 0, width, waist))
    lower = sprite.subsurface((0, waist, width, height - waist))
    frame = pygame.Surface((width, height + lift), pygame.SRCALPHA)
    upper = pygame.transform.scale(upper, (width, waist + lift))
    frame.blit(upper, (0, 0))
    frame.blit(lower, (0, waist + lift))
    return frame
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_merchant(surface, position, view, elapsed=0.0):
    # 상인 원본 이미지를 월드 위치에 표시합니다.
    x, y = position[0] - view.x, position[1] - view.y
    # 상인의 어깨가 오르내리는 높이를 시간에 따라 계산합니다.
    lift = round(1 + sin(elapsed * 2.6))
    sprite = merchant_idle_frame(lift)
    if sprite is not None:
        feet = (x, y + 24)
        draw_image(surface, "game/characters/player_shadow", (x - 17, feet[1] - 4, 34, 12))
        surface.blit(sprite, sprite.get_rect(midbottom=feet))
    draw_text(surface, "상인", (x, y - 50), 17, bold=True, anchor="midbottom")
#[AI] 끝

#[AI: ChatGPT] 시작
# 상점 안내 표시를 화면에 그립니다.
def draw_merchant_hint(surface, view):
    x, y = S.MERCHANT_POSITION[0] - view.x, S.MERCHANT_POSITION[1] - view.y
    rect = pygame.Rect(0, 0, 190, 38)
    rect.midbottom = x + 62, y - 77
    if rect.top < 66:
        rect.midtop = x + 62, y + 34
    rect.clamp_ip(surface.get_rect().inflate(-16, -16))
    # 상인 위 안내에 B 키와 상점 열기 문구를 함께 표시합니다.
    draw_key_hint(surface, "game/shop/interaction_frame", rect, "B", "상점 열기")
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_key_hint(surface, image_name, rect, key, label):
    # 키와 동작 이름을 안내 패널의 좌우에 표시합니다.
    draw_image(surface, image_name, rect, "fit")
    draw_text(surface, key, (rect.left + 34, rect.centery - 2), 17,
              OLIVE, center=True, bold=True)
    draw_text(surface, label, (rect.left + 59, rect.centery - 2), 17,
              anchor="midleft", bold=True)
#[AI] 끝


#[AI: ChatGPT] 시작
def merchant_in_range(position):
    # 상인 위에 안내를 표시할 접근 거리를 확인합니다.
    dx = position[0] - S.MERCHANT_POSITION[0]
    dy = position[1] - S.MERCHANT_POSITION[1]
    return dx * dx + dy * dy <= S.MERCHANT_INTERACTION_DISTANCE ** 2
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_stone_hint(surface, view, cell):
    # 게임 규칙에서 채집 가능하다고 확인한 돌에 안내를 표시합니다.
    # 채집 안내를 해당 돌의 중심에 맞춥니다.
    x, y = stone_center(cell)
    screen_x = x - view.x
    screen_y = y - view.y
    # 표시 문구에 사용할 값을 정합니다.
    label = "F로 돌 채집"
    width = font(16, bold=True).size(label)[0] + 36
    rect = pygame.Rect(0, 0, width, 36)
    rect.midbottom = screen_x, screen_y - 36
    if rect.top < 66:
        rect.midtop = screen_x, screen_y + 36
    rect.clamp_ip(surface.get_rect().inflate(-16, -16))
    draw_hud_panel(surface, rect)
    # 화면에 이미지 또는 안내 문구를 표시합니다.
    draw_text(surface, label, rect.center, 16, S.WHITE, center=True, bold=True)
#[AI] 끝


#[AI: ChatGPT] 시작
def preview_player_position(row):
    # 예시 플레이어의 위치를 타일에서 픽셀 좌표로 바꿉니다.
    # 플레이어 위치를 타일 단위에서 픽셀 단위로 바꿉니다.
    return pygame.Vector2(row[1:3]) * TILE
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_world(surface, state, my_id, field, *, helicopter_elapsed=0, merchant_elapsed=0,
               merchant_hint=False, boarding_hint=False, stone_hint=None):
    # 싱글 게임 상태를 픽셀 좌표로 옮겨 그립니다.
    players = state.get("players", ())
    own = None
    for row in players:
        if row[0] == my_id:
            own = row
            break
    position = S.HELIPAD_POSITION
    if own:
        position = preview_player_position(own)
    view = camera_view(position)
    field.draw(surface, view, state.get("stones", ()))
    # 상인 등장 여부에 사용할 값을 정합니다.
    merchant_present = state.get("phase") == S.PHASE_SHOP
    if merchant_present:
        draw_merchant(surface, S.MERCHANT_POSITION, view, merchant_elapsed)
    camera = (view.x / TILE, view.y / TILE)
    helicopter_stage = state.get("helicopter_stage", "idle")
    # 착륙한 헬기와 플레이어 중 어느 쪽을 앞에 그릴지 정합니다.
    feet_in_front = helicopter_stage == "landed" and position[1] >= S.HELICOPTER_LANDING[1]
    player_rects = []
    if feet_in_front:
        draw_helicopter(surface, view, helicopter_stage, helicopter_elapsed)
    draw_battle_objects(surface, state, camera)
    for row in players:
        if row[0] in state.get("boarded", ()) or not row[6]:
            continue
        center = world_to_screen(row[1], row[2], camera)
        aim = pygame.Vector2(cos(row[5]), sin(row[5]))
        draw_player(surface, center, row[7], aim, weapon=preview_weapon(row[11]))
        player_rects.append(pygame.Rect(center[0] - 40, center[1] - 36, 80, 72))
    if not feet_in_front:
        draw_helicopter(surface, view, helicopter_stage, helicopter_elapsed)
    if "core_hp" in state:
        draw_helipad_status(surface, view, state["core_hp"], state["core_max_hp"], player_rects)
    if stone_hint is not None:
        draw_stone_hint(surface, view, stone_hint)
    # 정비 시간에 상인 가까이에 있을 때만 상점 키를 표시합니다.
    if merchant_present and merchant_hint:
        draw_merchant_hint(surface, view)
    if helicopter_stage in ("landing", "landed"):
        draw_extraction_notice(surface, boarding_hint, helicopter_stage == "landed")
#[AI] 끝


#[AI: ChatGPT] 시작
# battle objects 표시를 화면에 그립니다.
def draw_battle_objects(surface, state, camera):
    # 원본 엔진에서 산성 공격 예고 범위를 읽습니다.
    cones = state.get("cones", ())
    if cones:
        draw_acid_cones(surface, cones, camera)
    for row in state.get("structures", ()):
        x, y = world_to_screen(row[1], row[2], camera)
        # 맵과 HUD에서 이 경우에만 다음 처리를 진행합니다.
        if row[4] == "turret":
            center = (x + TILE // 2, y + TILE // 2)
            pygame.draw.circle(surface, (33, 37, 32), center, TILE // 3)
            pygame.draw.circle(surface, (114, 123, 103), center, TILE // 4)
            barrel = (center[0], y + TILE // 8)
            pygame.draw.line(surface, (211, 214, 190), center, barrel, max(1, TILE // 9))
        else:
            draw_image(surface, "game/map/wall", (x, y, TILE, TILE))
    for row in state.get("puddles", ()):
        center = world_to_screen(row[1], row[2], camera)
        pygame.draw.circle(surface, (81, 105, 43), center, round(row[3] * TILE), 2)
    for row in state.get("lanes", ()):
        start = world_to_screen(row[1], row[2], camera)
        end = world_to_screen(row[3], row[4], camera)
        pygame.draw.line(surface, (179, 76, 47), start, end, 3)
    bosses = set()
    for row in state.get("bosses", ()):
        bosses.add(row["id"])
    for row in state.get("monsters", ()):
        px, py = world_to_screen(row[2], row[3], camera)
        size = 40
        if row[0] in bosses:
            size = 74
        rect = pygame.Rect(0, 0, size, size)
        rect.center = (px, py)
        draw_image(surface, "game/characters/enemy", rect, "fit")
    for row in state.get("bullets", ()):
        center = world_to_screen(row[2], row[3], camera)
        if row[1] == "p":
            color = (255, 219, 127)
        else:
            color = (231, 96, 89)
        pygame.draw.circle(surface, color, center, 3)
    for row in state.get("lobs", ()):
        progress = row[6]
        x = row[2] + (row[4] - row[2]) * progress
        y = row[3] + (row[5] - row[3]) * progress
        px, py = world_to_screen(x, y, camera)
        pygame.draw.circle(surface, (226, 152, 76), (px, py - round(44 * sin(progress * 3.14))), 5)
    for row in state.get("mines", ()):
        center = world_to_screen(row[1], row[2], camera)
        pygame.draw.circle(surface, (170, 129, 62), center, 6)
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_acid_cones(surface, cones, camera):
    # 엔진이 보내는 산성 공격의 예고 범위와 분출 범위를 그립니다.
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    colors = {S.CONE_WARN: (236, 189, 57, 70), S.CONE_LOCK: (245, 124, 42, 108),
              S.CONE_FIRE: (139, 218, 64, 155)}
    for _, x, y, direction, arc, reach, style in cones:
        center = world_to_screen(x, y, camera)
        points = [center]
        for step in range(13):
            angle = radians(direction - arc / 2 + arc * step / 12)
            edge_x = center[0] + round(cos(angle) * reach * TILE)
            edge_y = center[1] + round(sin(angle) * reach * TILE)
            points.append((edge_x, edge_y))
        color = colors.get(style, colors[S.CONE_WARN])
        pygame.draw.polygon(overlay, color, points)
        pygame.draw.polygon(overlay, (*color[:3], 220), points, 2)
    surface.blit(overlay, (0, 0))
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=8)
def hud_panel_image(size, image_name="hud/hud_panel"):
    # 패널 모서리와 테두리 두께를 유지하면서 내부를 지정한 크기로 늘립니다.
    source = load_png(image_name)
    if source is None or source.get_size() == size:
        return source

    width, height = source.get_size()
    target_width, target_height = size
    # 좌우 투명 여백과 모서리 장식을 함께 보존합니다.
    edge_x = min(26, (min(width, target_width) - 1) // 2)
    edge_y = min(9, (min(height, target_height) - 1) // 2)
    source_x = (0, edge_x, width - edge_x, width)
    source_y = (0, edge_y, height - edge_y, height)
    target_x = (0, edge_x, target_width - edge_x, target_width)
    target_y = (0, edge_y, target_height - edge_y, target_height)
    panel = pygame.Surface(size, pygame.SRCALPHA)
    for row in range(3):
        for column in range(3):
            area = pygame.Rect(source_x[column], source_y[row],
                               source_x[column + 1] - source_x[column],
                               source_y[row + 1] - source_y[row])
            part = source.subsurface(area)
            part_size = (target_x[column + 1] - target_x[column],
                         target_y[row + 1] - target_y[row])
            if part.get_size() != part_size:
                part = pygame.transform.smoothscale(part, part_size)
            panel.blit(part, (target_x[column], target_y[row]))
    return panel
#[AI] 끝


#[AI: ChatGPT] 시작
# hud panel 표시를 화면에 그립니다.
def draw_hud_panel(surface, rect, image_name="hud/hud_panel"):
    rect = pygame.Rect(rect)
    panel = hud_panel_image(rect.size, image_name)
    if panel is not None:
        surface.blit(panel, rect)
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=12)
def gauge_image(name, size):
    # 게이지 양끝의 비율을 유지하고 가운데 구간을 목표 너비에 맞춥니다.
    source = load_png(f"hud/{name}")
    if source is None:
        return None
    width, height = size
    cap = 12
    target_cap = round(cap * height / source.get_height())
    result = pygame.Surface(size, pygame.SRCALPHA)
    source_edges = (0, cap, source.get_width() - cap, source.get_width())
    target_edges = (0, target_cap, width - target_cap, width)
    # HUD 패널의 구간을 나눠 크기에 맞게 배치합니다.
    for index in range(len(source_edges) - 1):
        left = source_edges[index]
        part_width = source_edges[index + 1] - left
        x = target_edges[index]
        scaled_width = target_edges[index + 1] - x
        part = source.subsurface((left, 0, part_width, source.get_height()))
        scaled_part = pygame.transform.smoothscale(part, (scaled_width, height))
        result.blit(scaled_part, (x, 0))
    return result
#[AI] 끝


#[AI: ChatGPT] 시작
def draw_gauge(surface, name, rect, fraction, label, label_color=OLIVE, *, label_size=16,
               outline=1):
    # 패널에 인쇄된 테두리 안에 채움 이미지와 수치를 그립니다.
    fill = gauge_image(f"{name}_fill", rect.size)
    if fraction < 0:
        ratio = 0
    elif fraction > 1:
        ratio = 1
    else:
        ratio = fraction

    filled_width = round(rect.width * ratio)
    if fill is not None and filled_width:
        surface.blit(fill, rect, (0, 0, filled_width, rect.height))
    x, y = rect.center
    # 검은 글자 외곽선을 만들기 위해 중심에서 조금씩 벗어난 위치에 글자를 그립니다.
    offsets = ((-outline, 0), (outline, 0), (0, -outline), (0, outline))
    if outline > 1:
        offsets += ((-1, -1), (1, -1), (-1, 1), (1, 1))
    for dx, dy in offsets:
        draw_text(surface, label, (x + dx, y + dy), label_size, (14, 16, 12), center=True, bold=True)
    draw_text(surface, label, rect.center, label_size, label_color, center=True, bold=True)
#[AI] 끝


#[AI: ChatGPT] 시작
@lru_cache(maxsize=1)
def boss_frame_image():
    # 보스 프레임 PNG 바깥의 투명 여백을 제외하고 HUD 크기로 맞춥니다.
    image = load_png("hud/boss_health_frame")
    if image is None:
        return None
    art = image.subsurface(image.get_bounding_rect(min_alpha=128))
    return pygame.transform.smoothscale(art, S.UI_LAYOUT["hud"]["boss_size"])
#[AI] 끝



class HUD:
    # HUD 표시값의 보간과 레벨·골드 강조를 관리합니다.

    #[AI: ChatGPT] 시작
    def __init__(self):
        # 원본 HUD 배치와 초기 애니메이션 상태를 준비합니다.
        self.config = S.UI_LAYOUT["hud"]
        self.values = {}
        self.fills = {}
        self.level_flash = self.gold_flash = self.elapsed = 0.0
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def update(self, values, dt, *, snap=False):
        # 현재 수치에 맞춰 게이지 보간 및 변화 강조를 갱신합니다.
        # dt는 지난 프레임 이후 흐른 시간(초)입니다. 강조 효과의 남은 시간을 줄입니다.
        self.elapsed += dt
        self.level_flash = max(0, self.level_flash - dt)
        self.gold_flash = max(0, self.gold_flash - dt)
        if "level" in self.values and values.get("level") != self.values["level"]:
            self.level_flash = 1.0
            self.fills["xp"] = 0
        if "gold" in self.values and values.get("gold") != self.values["gold"]:
            self.gold_flash = 0.55
        # 현재 수치 / 최대 수치로 목표 채움 비율을 계산합니다.
        # snap=True일 때만 애니메이션 없이 즉시 맞춥니다.
        for key, limit in (("hp", "max_hp"), ("xp", "required_xp")):
            if values.get(limit, 0) > 0:
                target = values.get(key, 0) / values[limit]
            else:
                target = 0
            current = self.fills.get(key, target)
            if snap:
                self.fills[key] = target
            else:
                # 현재값과 목표값의 차이를 경과 시간에 따라 줄여 게이지를 부드럽게 움직입니다.
                self.fills[key] = target + (current - target) * exp(-12 * dt)
        self.values = dict(values)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw(self, surface, character_name, character_id=None, skill_slots=()):
        # 체력, 경험치, 레벨과 골드를 원본 프레임 위에 표시합니다.
        hp = self.values.get("hp", "—")
        maximum = self.values.get("max_hp", "—")
        xp = self.values.get("xp", "—")
        required = self.values.get("required_xp", "—")
        gold = self.values.get("gold")
        config = self.config
        health_panel = pygame.Rect(config["health_panel"])
        draw_image(surface, "hud/gameplay_panel", health_panel)

        def panel_area(left, top, right, bottom):
            # 1000×112 PNG에 그려진 내부 테두리를 표시 크기로 환산합니다.
            x = round(left * health_panel.width / 1000)
            y = round(top * health_panel.height / 112)
            return pygame.Rect(health_panel.x + x, health_panel.y + y,
                               round(right * health_panel.width / 1000) - x,
                               round(bottom * health_panel.height / 112) - y)

        health = panel_area(*config["health"])
        experience = panel_area(*config["experience"])
        icon = panel_area(*config["character_icon"])
        name = panel_area(*config["character_name"])
        if character_id:
            draw_image(surface, f"character_select/{character_id}_emblem", icon, "fit")
        dead = self.values.get("character_state") == "dead"
        if dead:
            status_width = font(12).size("사망")[0]
            name.width -= status_width + 4
            draw_text(surface, "사망", (name.right + 4, name.centery),
                      12, (255, 149, 117), anchor="midleft")
        name_size = config["character_name_size"]
        if dead:
            name_size = config["dead_name_size"]
        draw_text(surface, character_name, name.center, name_size, center=True, bold=True)
        critical = isinstance(maximum, (int, float)) and isinstance(hp, (int, float)) and hp <= maximum * 0.3
        warning = (255, 149 + round(23 * sin(self.elapsed * 8)), 117)
        health_image = "health"
        # 체력 문구는 흰색을 기본으로 하고 위급할 때 강조색을 사용합니다.
        health_color = S.WHITE
        if critical:
            health_image = "health_low"
            health_color = warning
        # 현재 체력에 맞춰 체력바의 채움과 수치 문구를 그립니다.
        draw_gauge(surface, health_image, health,
                   self.fills.get("hp", 0), f"HP {hp} / {maximum}", health_color, outline=2)
        level = panel_area(*config["level"])
        highlight = (255, 217, 131)
        level_color = OLIVE
        if self.level_flash:
            level_color = highlight
        draw_text(surface, f'LV. {self.values.get("level", "—")}', level.center, config["level_size"],
                  level_color, center=True, bold=True)
        draw_gauge(surface, "exp", experience, self.fills.get("xp", 0), f"EXP {xp} / {required}")
        round_rect = pygame.Rect(config["round"])
        self.draw_round(surface, round_rect)
        boss = self.values.get("boss")
        if boss is not None:
            self.draw_boss(surface, round_rect, *boss)
        # HUD에 장착된 기술 아이콘과 발동 키를 그립니다.
        self.draw_skills(surface, skill_slots)
        # 건축 가능한 직업의 HUD에 돌 보유량을 표시합니다.
        if self.values.get("can_build"):
            self.draw_stone_balance(surface)
        money = pygame.Rect(config["money"])
        draw_image(surface, "hud/money_frame", money, "fit")
        ix, iy, iw, ih = config["money_icon"]
        draw_image(surface, COIN_ICON, (money.left + ix, money.centery + iy, iw, ih), "fit")
        money_label = "보유 골드"
        label_x = money.left + config["money_label_x"]
        text_y = money.centery + config["money_text_y"]
        label_size = config["money_label_size"]
        draw_text(surface, money_label, (label_x, text_y),
                  label_size, MUTED, anchor="midleft")
        if gold is not None:
            amount = f'{gold:,}'
        else:
            amount = '—'
        amount_right = money.right - config["money_amount_right"]
        amount_width = amount_right - label_x - font(label_size).size(money_label)[0] - config["money_text_gap"]
        amount_size = config["money_amount_size"]
        # 골드가 길어지면 최소 글자 크기까지 줄여 패널 밖으로 나가지 않게 합니다.
        while (font(amount_size, bold=True).size(amount)[0] > amount_width
               and amount_size > config["money_amount_min_size"]):
            amount_size -= 1
        draw_text(surface, amount, (amount_right, text_y),
                  amount_size, S.WHITE, bold=True, anchor="midright")
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_boss(self, surface, round_rect, name, hp, maximum):
        # 라운드 HUD 바로 아래에 보스 이름과 현재 체력을 표시합니다.
        image = boss_frame_image()
        if image is None:
            return
        config = self.config
        frame = image.get_rect(midtop=(round_rect.centerx, round_rect.bottom + config["boss_gap"]))
        surface.blit(image, frame)
        draw_text(surface, name, (frame.centerx, frame.top + config["boss_name_y"]),
                  config["boss_name_size"], S.WHITE, center=True, bold=True)
        gauge = pygame.Rect((0, frame.top + config["boss_gauge_y"]), config["boss_gauge_size"])
        gauge.centerx = frame.centerx
        if maximum > 0:
            fraction = hp / maximum
        else:
            fraction = 0
        draw_gauge(surface, "health_low", gauge, fraction,
                   f"HP {hp:,} / {maximum:,}", S.WHITE, label_size=config["boss_hp_size"])
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_round(self, surface, rect):
        # 현재 웨이브와 게임 시작 후 경과 시간을 표시합니다.
        draw_image(surface, "hud/round_display_frame", rect, "fit")
        # HUD에 전달된 현재 웨이브 번호와 경과 시간을 읽습니다.
        number = self.values.get("wave", 1)
        elapsed = self.values.get("elapsed_time", 0)
        clock = "00:00"
        if type(elapsed) in (int, float) and isfinite(elapsed):
            total_seconds = int(round(elapsed, 6))

            if total_seconds < 0:
                total_seconds = 0

            minutes = total_seconds // 60
            seconds = total_seconds % 60

            clock = f"{minutes:02d}:{seconds:02d}"
        divider = rect.left + round(rect.width * self.config["round_divider_ratio"])
        left = pygame.Rect(rect.left + 12, rect.top, divider - rect.left - 21, rect.height)
        right = pygame.Rect(divider + 9, rect.top, rect.right - divider - 21, rect.height)
        if number is None:
            number = "—"
        # 화면에 이미지 또는 안내 문구를 표시합니다.
        draw_text(surface, f"WAVE {number}",
                  left.center, self.config["round_text_size"], S.WHITE, center=True, bold=True)
        draw_text(surface, clock, right.center, self.config["time_text_size"], S.WHITE,
                  center=True, mono=True, bold=True)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_stone_balance(self, surface):
        # 건축물 설치 재화인 돌의 아이콘과 보유량을 표시합니다.
        # HUD 패널의 배치와 내부 아이콘 좌표는 config에서 읽습니다.
        rect = pygame.Rect(self.config["stone"])
        draw_hud_panel(surface, rect)
        # 아이콘에 사용할 값을 정합니다.
        ix, iy, iw, ih = self.config["stone_icon"]
        icon = pygame.Rect(rect.left + ix, rect.centery + iy, iw, ih)
        draw_image(surface, "game/props/rock_pile", icon, "fit")
        draw_text(surface, self.values.get("stones", 0),
                  (rect.left + self.config["stone_text_x"], rect.centery),
                  self.config["stone_text_size"], OLIVE, bold=True, anchor="midleft")
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_skills(self, surface, skills):
        # 기존 HUD 프레임에 고정 키와 스킬 아이콘을 표시합니다.
        # 설정에 저장된 슬롯별 좌표에서 스킬 칸을 그립니다.
        for index, slot in enumerate(self.config["skills"]):
            rect = pygame.Rect(slot)
            draw_image(surface, "hud/skill_slot", rect, "fit")
            if index < len(skills) and skills[index]:
                # 슬롯에 배정된 스킬과 사용 가능 여부를 읽습니다.
                skill, active = skills[index]
                # 아이콘 영역에 사용할 값을 정합니다.
                inset = self.config["skill_icon_inset"]
                icon_rect = rect.inflate(-inset, -inset).move(0, self.config["skill_icon_y"])
                icon = basic_skill_icon(skill, icon_rect.size)
                #[AI: Claude] 시작
                # 기본 스킬 아이콘이 없으면(증강) 증강 카드 아이콘을 씀
                if icon is None and skill in S.AUGMENT_ICONS:
                    icon = ui_image(S.AUGMENT_ICONS[skill], icon_rect.size, "fit")
                #[AI] 끝
                if icon is not None:
                    if not active:
                        icon = icon.copy()
                        icon.set_alpha(125)
                    surface.blit(icon, icon.get_rect(center=icon_rect.center))
            # 맵과 HUD에서 이 경우에만 다음 처리를 진행합니다.
            #[AI: Claude] 시작
            # 빈 칸은 앞 두 칸만 Q, E. 스킬이 있으면 그 스킬의 실제 키 (무기 교체 1/2, 증강 Q·C·3·우클릭)
            key = ("Q", "E")[index] if index < 2 else None
            if index < len(skills) and skills[index]:
                key = S.SKILL_KEYS.get(skills[index][0], key)
            if key:
            #[AI] 끝
                kx, ky = self.config["skill_key_pos"]
                draw_text(surface, key, (rect.left + kx, rect.top + ky),
                          self.config["skill_key_size"], OLIVE, bold=True)
    #[AI] 끝


# 메뉴와 캐릭터·라운드 선택
class Scene:
    # 모든 씬의 부모 클래스.

    # 화면 배경음에 사용할 값을 정합니다.
    music_track = "menu"

    def __init__(self, app):
        # 공통 App 객체를 저장해 화면 전환과 설정에 접근합니다.
        self.app = app

    def handle_event(self, event):
        # 자식 화면이 키보드와 마우스 입력을 처리하도록 제공하는 기본 함수입니다.
        pass

    def update(self, dt):
        # 자식 화면이 매 프레임 상태를 갱신하도록 제공하는 기본 함수입니다.
        pass

    def draw(self, surface):
        # 자식 화면이 내용을 그리도록 제공하는 기본 함수입니다.
        pass


# 직업 ID, 이름, 호출명, 역할, 기본 기술 이름과 설명, 캐릭터 특징.



#[AI: ChatGPT] 시작
def make_skill_icon(character):
    # 선택창 테두리 안에 캐릭터의 기본 기술 그림을 표시합니다.
    # 아이콘에 사용할 값을 정합니다.
    icon = pygame.Surface((36, 36), pygame.SRCALPHA)
    pygame.draw.rect(icon, (28, 32, 26, 235), icon.get_rect(), border_radius=7)
    pygame.draw.rect(icon, OLIVE, icon.get_rect(), 1, border_radius=7)
    picture = basic_skill_icon(S.CHARACTER_PREVIEW_SKILL[character], (28, 28))
    if picture is not None:
        icon.blit(picture, picture.get_rect(center=icon.get_rect().center))
    return icon
#[AI] 끝


#[AI: ChatGPT] 시작
class StoryPauseScene(Scene):
    # 컷신 전에 음악과 효과음을 끄고 검은 화면을 잠시 보여줍니다.
    music_track = None

    def __init__(self, app):
        super().__init__(app)
        self.elapsed = 0
        self.duration = S.UI_LAYOUT["story"][self.duration_key]
        if pygame.mixer.get_init():
            pygame.mixer.stop()

    def update(self, dt):
        self.elapsed += dt
        if self.elapsed >= self.duration:
            # 컷신 자체의 페이드를 사용해 화면 전환 효과음이 나지 않게 합니다.
            self.app.change_scene(StoryScene(self.app, self.story_kind, self.next_scene))

    def draw(self, surface):
        surface.fill(S.BLACK)
        # 메인 메뉴와 같은 로고 크기를 사용하고 화면 가운데에 맞춥니다.
        logo = pygame.Rect(S.UI_LAYOUT["main_menu"]["logo"])
        logo.center = surface.get_rect().center
        draw_image(surface, "main_menu/game_logo", logo, "fit")


class IntroPauseScene(StoryPauseScene):
    story_kind = "intro"
    duration_key = "intro_pause_seconds"

    @staticmethod
    def next_scene(app):
        return CharacterSelectScene(app)

class EndingPauseScene(StoryPauseScene):
    story_kind = "ending"
    duration_key = "ending_pause_seconds"

    @staticmethod
    def next_scene(app):
        return RoundSelectScene(app)
#[AI] 끝


#[AI: ChatGPT] 시작
class StoryScene(Scene):
    # 오프닝과 엔딩의 이미지, 자막, 입력과 장면 전환을 같은 방식으로 처리합니다.
    def __init__(self, app, kind, next_scene):
        super().__init__(app)
        self.layout = S.UI_LAYOUT["story"]
        sequence = S.STORY_SEQUENCES[kind]
        self.scenes = sequence["scenes"]
        self.music_track = sequence["music"]
        self.next_scene = next_scene
        self.next_button = Button(self.layout["next"], "넘기기", self.advance, skin="common/button")
        self.skip = Button(self.layout["skip"], "스킵하기", self.finish, skin="common/button")
        self.finished = False
        self.input_used = False
        self.fade = pygame.Surface(S.UI_SIZE)
        self.fade.fill(S.BLACK)

        # 자막을 읽을 수 있도록 화면 아래로 갈수록 검은색을 진하게 합성합니다.
        height = self.layout["gradient_height"]
        self.gradient = pygame.Surface((S.UI_SIZE[0], height), pygame.SRCALPHA)
        for y in range(height):
            alpha = round(238 * (y / (height - 1)) ** 0.65)
            pygame.draw.line(self.gradient, (0, 0, 0, alpha), (0, y), (S.UI_SIZE[0], y))
        self.load_cut(0)

    def load_cut(self, index):
        # 완성된 문장으로 미리 줄을 나눠 타이핑 중 줄 위치가 바뀌지 않게 합니다.
        self.index = index
        self.image, self.title, paragraphs = self.scenes[index]
        self.lines = []
        for paragraph in paragraphs:
            lines = wrap_text(paragraph, self.layout["font_size"], self.layout["subtitle_width"])
            self.lines.extend(lines)
        self.character_count = 0
        for line in self.lines:
            self.character_count += len(line)
        self.visible_characters = 0
        self.elapsed = 0
        self.fade_stage = "in"
        self.fade_elapsed = 0

    def finish(self):
        # 앱의 페이드가 끝나면 지정된 다음 화면으로 한 번만 이동합니다.
        if self.finished:
            return
        self.finished = True
        self.app.change_scene(self.next_scene, fade=True)

    def next_cut(self):
        if self.index + 1 == len(self.scenes):
            self.finish()
        else:
            self.fade_stage = "out"
            self.fade_elapsed = 0

    def advance(self):
        # 첫 입력은 남은 자막을 보여주고, 자막이 다 나온 뒤의 입력은 장면을 넘깁니다.
        if self.finished or self.fade_stage or self.input_used:
            return

        self.input_used = True
        if self.visible_characters < self.character_count:
            self.visible_characters = self.character_count
        else:
            self.next_cut()

    def handle_event(self, event):
        if self.finished:
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.finish()
            return
        if self.skip.handle_event(event):
            return

        # 전환 중에는 진행 버튼과 진행 키를 막습니다.
        if self.fade_stage or self.input_used:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                self.advance()
        else:
            self.next_button.handle_event(event)

    def update(self, dt):
        # 종료 페이드에 맞춰 스토리 음악만 낮추고 다음 화면에서 정상 볼륨으로 시작합니다.
        if self.finished:
            if pygame.mixer.get_init() and _music_track == self.music_track:
                progress = max(0, self.app.fade_elapsed) / S.FADE_OUT
                volume = _music_gain / 3 * max(0, 1 - progress)
                pygame.mixer.music.set_volume(volume)
            return

        self.input_used = False
        pointer = pointer_position()
        self.skip.update(pointer, dt)
        self.next_button.enabled = self.fade_stage is None
        self.next_button.update(pointer, dt)
        if self.fade_stage:
            self.fade_elapsed += dt
            if self.fade_elapsed < self.layout["fade_seconds"]:
                return
            if self.fade_stage == "out":
                self.load_cut(self.index + 1)
            else:
                self.fade_stage = None
            return

        # 자막이 다 나오면 다음 진행 입력을 기다립니다.
        if self.visible_characters < self.character_count:
            self.elapsed += dt
            speed = self.layout["characters_per_second"]
            typed = int(self.elapsed * speed)
            self.visible_characters = min(typed, self.character_count)

    def draw(self, surface):
        # cover는 비율을 유지해 화면을 채우고, 이미지가 없으면 검은 화면에 자막을 그립니다.
        surface.fill(S.BLACK)
        draw_image(surface, self.image.removesuffix(".png"), surface.get_rect(), "cover")
        surface.blit(self.gradient, (0, S.UI_SIZE[1] - self.gradient.get_height()))
        draw_text(surface, self.title, self.layout["title_pos"], self.layout["title_size"], bold=True)
        remaining = self.visible_characters
        x = self.layout["subtitle_x"]
        y = self.layout["subtitle_y"]
        for line in self.lines:
            if remaining <= 0:
                break
            draw_text(surface, line[:remaining], (x, y), self.layout["font_size"])
            remaining -= len(line)
            y += self.layout["line_spacing"]
        counter = f"{self.index + 1} / {len(self.scenes)}"
        draw_text(surface, counter, self.layout["counter_pos"], self.layout["counter_size"])
        self.next_button.draw(surface)
        self.skip.draw(surface)

        if self.fade_stage:
            progress = min(1, self.fade_elapsed / self.layout["fade_seconds"])
            if self.fade_stage == "in":
                progress = 1 - progress
            self.fade.set_alpha(round(progress * 255))
            surface.blit(self.fade, (0, 0))
#[AI] 끝


class MenuScene(Scene):
    # 메뉴마다 공통으로 쓸 버튼 처리 틀입니다.
    # 메뉴에서 공유하는 이미지 버튼과 입력을 처리합니다.

    #[AI: ChatGPT] 시작
    def __init__(self, app):
        # app을 연결하고 화면 버튼 목록을 준비합니다.
        super().__init__(app)
        # 메뉴 화면에서 사용할 buttons 값을 정합니다.
        self.buttons = []
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def handle_event(self, event):
        # 현재 메뉴의 버튼에 입력을 전달합니다.
        # 버튼 목록을 돌며 각 버튼에 입력을 전달하거나 상태를 갱신합니다.
        for button in self.buttons:
            if button.handle_event(event):
                break
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def update(self, dt):
        # 프레임 시간 dt(초)만큼 버튼 상태를 갱신합니다. 반환값은 없습니다.
        if self.app.fade_phase != 'in':
            mouse = pointer_position()
        else:
            mouse = (-1, -1)
        for button in self.buttons:
            # 마우스 위치와 경과 시간으로 버튼의 호버와 배율을 갱신합니다.
            button.update(mouse, dt)
    #[AI] 끝



class MainMenuScene(MenuScene):
    # 좀비서바이벌 메인 메뉴입니다.

    #[AI: ChatGPT] 시작
    def __init__(self, app):
        # 원본 메뉴 배치에 기존 클라이언트의 버튼 동작을 연결합니다.
        super().__init__(app)
        # 화면UI 원본의 로고 영역, 첫 버튼 영역, 세로 간격입니다.
        layout = S.UI_LAYOUT["main_menu"]
        self.logo_rect = pygame.Rect(layout["logo"])
        base = pygame.Rect(layout["button"])
        spacing = layout["spacing"]
        # 버튼을 누를 때 호출할 함수를 연결합니다. 괄호 없이 넘겨야 클릭할 때 실행됩니다.
        self.buttons = [Button(base.move(0, 0),"게임 시작", self.start_single,skin="main_menu/button")]
        self.buttons.append(Button(base.move(0, spacing * len(self.buttons)),"설정", app.settings_menu.show,skin="main_menu/button"))
        self.buttons.append(Button(base.move(0, spacing * len(self.buttons)),"게임 종료", app.quit,skin="main_menu/button"))
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def handle_event(self, event):
        # 설정 패널이 표시되는 동안 메인 메뉴 입력을 차단합니다.
        if self.app.settings_menu.modal.visible:
            self.app.settings_menu.handle_event(event)
        else:
            super().handle_event(event)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def update(self, dt):
        # 공유 설정 패널을 갱신하고 메인 버튼 호버를 처리합니다.
        settings = self.app.settings_menu
        settings.update(dt)
        if settings.modal.visible:
            for button in self.buttons:
                button.update((-1, -1), dt)
        else:
            super().update(dt)
    #[AI] 끝

    def start_single(self):
        # 게임 시작 버튼을 누르면 캐릭터 선택 화면으로 페이드 전환합니다.
        #[AI: ChatGPT] 시작
        if S.story:
            self.app.change_scene(IntroPauseScene, fade=True)
        else:
            self.app.change_scene(CharacterSelectScene, fade=True)
    #[AI] 끝


    def draw(self, surface):
        # surface에 원본 메인 메뉴 이미지와 버튼을 그립니다. 반환값은 없습니다.
        # 화면에 이미지 또는 안내 문구를 표시합니다.
        draw_image(surface, "main_menu/background", surface.get_rect())
        draw_image(surface, "main_menu/game_logo", self.logo_rect, "fit")
        for button in self.buttons:
            #[AI: ChatGPT] 시작
            button.draw(surface, selected=button.hovered)
            #[AI] 끝
        #[AI: ChatGPT] 시작
        layout = S.UI_LAYOUT["main_menu"]
        draw_text(surface, f"VERSION {S.GAME_VERSION}", layout["version_pos"],
                  layout["version_size"], MUTED, mono=True, styled=True)
        #[AI] 끝
        self.app.settings_menu.draw(surface)


class CharacterSelectScene(MenuScene):
    # 직업 4종의 미리보기와 확정 선택을 관리합니다.

    def __init__(self, app):
        # app에 저장된 직업 ID를 복원하고 원본 직업 카드와 설명을 준비합니다.
        super().__init__(app)
        #[AI: ChatGPT] 시작
        # 이전에 확정한 직업이 있으면 해당 카드 번호를 복원합니다.
        self.selected = 0
        for i, row in enumerate(S.CHARACTER_MENU):
            if row[0] == app.selected_character:
                self.selected = i
                break
        #[AI] 끝
        # 미리보기 대상과 일러스트 전환 직전 프레임
        self.preview = self.selected
        self.illustration_elapsed = S.ILLUSTRATION_FADE
        self.previous_art = None
        self.art_frame = pygame.Surface(S.UI_SIZE).convert()
        self.skill_icons = {}
        for row in S.CHARACTER_MENU:
            self.skill_icons[row[0]] = make_skill_icon(row[0])
        #[AI: ChatGPT] 시작
        # 설명의 줄바꿈 폭은 패널 너비에서 좌우 여백을 뺀 값입니다.
        layout = S.UI_LAYOUT["character_select"]
        text_width = S.SELECT_INFO[2] - layout["text_margin"] * 2
        self.descriptions = []
        for row in S.CHARACTER_MENU:
            skill_text = wrap_text(row[5], layout["body_text_size"], text_width)
            traits = wrap_text(row[6], layout["body_text_size"], text_width)
            self.descriptions.append((skill_text, traits))
        #[AI] 끝
        card = pygame.Rect(layout["card"])
        self.cards = []
        for i, row in enumerate(S.CHARACTER_MENU):
            card_rect = card.move(i * layout['spacing'], 0)
            button = Button(card_rect, row[1], self.choose, click_args=(i,),
                            skin='character_select/card', role=row[0])
            self.cards.append(button)
        self.buttons = list(self.cards)
        self.buttons.append(Button(S.SELECT_BACK, "뒤로 가기", self.go_back,
                                   skin="character_select/button"))
        self.buttons.append(Button(S.SELECT_START, "다음으로", self.choose_round,
                                   skin="character_select/button", accent=True))

    #[AI: ChatGPT] 시작
    def choose(self, index):
        # 직업 목록의 index 위치를 선택하고 해당 ID를 App에 저장합니다. 반환값은 없습니다.
        self.selected = index
        self.app.selected_character = S.CHARACTER_MENU[index][0]
        play_sound("confirm")
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def go_back(self):
        # 메인 메뉴로 페이드 전환을 요청합니다. 반환값은 없습니다.
        play_sound("back")
        self.app.change_scene(MainMenuScene, fade=True)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def choose_round(self):
        # 현재 직업 ID를 저장하고 라운드 선택 화면으로 전환합니다.
        self.app.selected_character = S.CHARACTER_MENU[self.selected][0]
        play_sound("confirm")
        self.app.change_scene(RoundSelectScene, fade=True)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def handle_event(self, event):
        # ESC로 돌아가고 그 외 입력은 공통 버튼 처리에 맡깁니다.
        # 현재 입력 이벤트의 종류를 확인합니다.
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.go_back()
        else:
            super().handle_event(event)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def update(self, dt):
        # dt(초)로 버튼과 일러스트 전환을 갱신합니다. 반환값은 없습니다.
        # 미리보기를 갱신하기 전에 메뉴의 공통 버튼 처리를 실행합니다.
        super().update(dt)
        preview = self.selected
        for i, card in enumerate(self.cards):
            if card.hovered:
                preview = i
                break
        if preview != self.preview:
            self.previous_art = self.art_frame.copy()
            self.preview = preview
            self.illustration_elapsed = 0.0
        self.illustration_elapsed += dt
    #[AI] 끝

    def draw(self, surface):
        # surface에 미리보기, 정보 패널, 직업 버튼을 그립니다. 반환값은 없습니다.
        #[AI: ChatGPT] 시작
        # 마우스가 가리키는 직업 ID로 일러스트 이미지 경로를 결정합니다.
        key = S.CHARACTER_MENU[self.preview][0]
        rect = self.art_frame.get_rect()
        self.art_frame.fill(S.BLACK)
        draw_image(self.art_frame, "character_select/background", rect)
        inset = S.SELECT_FRAME_INSET * 2
        art = self.art_frame.subsurface(rect.inflate(-inset, -inset))
        draw_image(art, f"character_select/{key}_illustration", art.get_rect(), "cover")
        if self.previous_art is not None:
            progress = min(1.0, self.illustration_elapsed / S.ILLUSTRATION_FADE)
            if progress < 1.0:
                self.previous_art.set_alpha(round(255 * (1 - progress)))
                self.art_frame.blit(self.previous_art, (0, 0))
            else:
                self.previous_art = None
        surface.blit(self.art_frame, (0, 0))
        draw_image(surface, "character_select/screen_frame", rect)
        self.draw_info(surface)
        for i, button in enumerate(self.buttons):
            button.draw(surface, selected=i == self.selected)
        self.draw_selected_character(surface)
        #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_selected_character(self, surface):
        # 다음 버튼 왼쪽에 확정한 직업의 문장과 이름을 그립니다.
        row = S.CHARACTER_MENU[self.selected]
        key = row[0]
        name = row[1]
        next_button = self.buttons[-1].rect
        layout = S.UI_LAYOUT["character_select"]
        # 다음 버튼의 위치를 기준으로 선택 완료 표시를 배치합니다.
        badge_width = layout["badge_width"]
        badge = pygame.Rect(next_button.left - badge_width - layout["badge_gap"],
                            next_button.top, badge_width, next_button.height)
        draw_image(surface, "character_select/button_normal", badge)
        ix, iy, iw, ih = layout["badge_icon"]
        draw_image(surface, f"character_select/{key}_emblem",
                   (badge.left + ix, badge.centery + iy, iw, ih), "fit")
        draw_text(surface, f"선택된 캐릭터: {name}", (badge.left + layout["badge_text_x"], badge.centery),
                  layout["badge_text_size"], INK,
                  anchor="midleft", bold=True, styled=True)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_info(self, surface):
        # 미리보기 직업의 설명과 특성을 surface의 왼쪽 패널에 그립니다. 반환값은 없습니다.
        key, name, _, _, skill, _, _ = S.CHARACTER_MENU[self.preview]
        skill_lines, trait_lines = self.descriptions[self.preview]
        x, y, width, _ = S.SELECT_INFO
        draw_image(surface, "character_select/info_panel", S.SELECT_INFO)
        layout = S.UI_LAYOUT["character_select"]
        name_center_y = y + layout["name_y"]
        emblem_size = layout["emblem_size"]
        logo = pygame.Rect(x + layout["emblem_x"], 0, emblem_size, emblem_size)
        logo.centery = name_center_y + layout["emblem_y_offset"]
        draw_image(surface, f"character_select/{key}_emblem", logo)
        draw_text(surface, name, (x + layout["name_x"], name_center_y),
                  layout["name_size"], INK, bold=True, anchor="midleft", styled=True)
        icon_x, icon_y = layout["skill_icon_pos"]
        surface.blit(self.skill_icons[key], (x + icon_x, y + icon_y))
        title_x, title_y = layout["skill_title_pos"]
        draw_text(surface, f"기본 기술 — {skill}", (x + title_x, y + title_y),
                  layout["skill_title_size"], OLIVE, bold=True, anchor="midleft", styled=True)
        # 설명의 줄 수에 맞춰 구분선과 특징 문단도 함께 내려갑니다.
        margin = layout["text_margin"]
        spacing = layout["line_spacing"]
        for i, line in enumerate(skill_lines):
            draw_text(surface, line, (x + margin, y + layout["skill_text_y"] + i * spacing),
                      layout["body_text_size"], INK, styled=True)
        divider = y + layout["divider_y"] + spacing * len(skill_lines)
        draw_image(surface, "common/divider", (x + margin, divider, width - margin * 2, 1))
        draw_text(surface, "캐릭터 특징", (x + margin, divider + layout["traits_title_gap"]),
                  layout["skill_title_size"], OLIVE, bold=True, styled=True)
        for i, line in enumerate(trait_lines):
            draw_text(surface, line, (x + margin, divider + layout["traits_text_gap"] + i * spacing),
                      layout["body_text_size"], INK, styled=True)
    #[AI] 끝


#[AI: ChatGPT] 시작
class RoundSelectScene(MenuScene):
    # 1~5라운드의 잠금 상태를 표시하고 열린 라운드를 시작합니다.

    # 이 화면에서 사용할 초기 상태와 구성 요소를 준비합니다.
    def __init__(self, app):
        # 라운드별 버튼과 잠금 상태, 이전/시작 버튼을 초기화합니다.
        super().__init__(app)
        layout = S.UI_LAYOUT["round_select"]
        self.panel = pygame.Rect(layout["panel"])
        self.character_name = S.CHARACTER_MENU[0][1]
        for row in S.CHARACTER_MENU:
            if row[0] == app.selected_character:
                self.character_name = row[1]
                break
        self.selected = None  # 열린 라운드를 선택한 뒤 시작 버튼을 활성화합니다.
        slot = pygame.Rect(layout["slot"])
        self.rounds = []
        for number in range(1, S.ROUND_COUNT + 1):
            slot_rect = slot.move((number - 1) * layout['spacing'], 0)
            button = Button(slot_rect, '', self.choose_round, click_args=(number,),
                            skin='round/slot', enabled=self.can_start_round(number))
            self.rounds.append(button)
        self.back = Button(layout["back"], "전으로", self.go_back, skin="common/button")
        self.start = Button(layout["start"], "게임 시작", self.start_round,
                            skin="common/button", enabled=False)
        self.buttons = list(self.rounds)
        self.buttons.append(self.back)
        self.buttons.append(self.start)

    def can_start_round(self, number):
        #[AI: ChatGPT] 시작
        # 해당 실행에서 이전 라운드를 성공하면 다음 라운드를 선택할 수 있습니다.
        return number is not None and 1 <= number <= self.app.unlocked_round
        #[AI] 끝

    def choose_round(self, number):
        # 열린 라운드를 확정하고 시작 버튼을 활성화합니다.
        if not self.can_start_round(number):
            return
        self.selected = number
        self.start.enabled = True
        play_sound("confirm")

    def start_round(self):
        # 확정한 라운드의 UI 미리보기 화면을 엽니다.
        if not self.can_start_round(self.selected):
            return
        play_sound("confirm")
        #[AI: ChatGPT] 시작
        self.app.selected_round = self.selected
        #[AI] 끝
        self.app.change_scene(PreviewScene, fade=True)

    # 뒤로 가기 효과음을 내고 이전 선택 화면으로 돌아갑니다.
    def go_back(self):
        play_sound("back")
        self.app.change_scene(CharacterSelectScene, fade=True)

    # 입력을 현재 열린 화면이나 버튼에 전달합니다.
    def handle_event(self, event):
        # Esc는 캐릭터 선택으로 돌아가고, 나머지 입력은 메뉴 버튼에 전달합니다.
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.go_back()
        else:
            super().handle_event(event)

    def draw(self, surface):
        # 패널에 사용할 값을 정합니다.
        # 배경과 선택 패널을 먼저 그린 뒤 라운드 슬롯과 버튼을 합성합니다.
        panel = self.panel
        layout = S.UI_LAYOUT["round_select"]
        draw_image(surface, "round/background", surface.get_rect())
        draw_image(surface, "round/panel", panel)
        draw_text(surface, "라운드 선택", (panel.centerx, panel.top + layout["title_y"]), layout["title_size"], INK,
                  center=True, bold=True, styled=True)
        draw_text(surface, f"선택 직업  ·  {self.character_name}", (panel.centerx, panel.top + layout["character_y"]),
                  layout["character_size"], MUTED, center=True, styled=True)
        draw_image(surface, "common/divider", (panel.centerx - layout["divider_width"] // 2,
                    panel.top + layout["divider_y"], layout["divider_width"], 2))
        
        #[AI: ChatGPT] 시작
        number = 1

        for button in self.rounds:
            self.draw_round_slot(surface, number, button)
            number += 1
        #[AI] 끝
            
        self.back.draw(surface)
        self.start.draw(surface)
        # 메뉴 화면에서 이 경우에만 다음 처리를 진행합니다.
    def draw_round_slot(self, surface, number, button):
        # 라운드 번호, 잠금 상태와 선택 강조를 슬롯에 그립니다.
        layout = S.UI_LAYOUT["round_select"]
        rect = button.scaled_rect()
        selected = number == self.selected
        state = button.image_state(selected)
        if state == "normal":
            opacity = 222
        elif state == "disabled":
            opacity = 130
        elif state == "pressed":
            opacity = 190
        else:
            opacity = 255
        draw_image(surface, f"{button.skin}_normal", rect, opacity=opacity)
        if selected:
            draw_image(surface, "round/slot_selection_outline", rect)
        if selected:
            number_color = OLIVE
        elif button.enabled:
            number_color = INK
        else:
            number_color = MUTED
        draw_text(surface, "ROUND", (rect.centerx, rect.top + layout["slot_title_y"]), layout["slot_title_size"], MUTED,
                  center=True, mono=True, bold=True)
        draw_text(surface, f"{number:02d}", (rect.centerx, rect.top + layout["slot_number_y"]), layout["slot_number_size"], number_color,
                  center=True, mono=True, bold=True, styled=True)
        icon = pygame.Rect((0, 0), layout["slot_icon_size"])
        icon.center = rect.centerx, rect.centery + layout["slot_icon_y"]
        if button.enabled:
            image = "round/entry"
            opacity = 255
        else:
            image = "round/lock"
            opacity = 180
        draw_image(surface, image, icon, "fit", opacity=opacity)
        if selected:
            label = '선택됨'
        elif button.enabled:
            label = '시작 가능'
        else:
            label = '잠김'
        draw_text(surface, label,
                  (rect.centerx, rect.bottom - layout["slot_label_bottom"]), layout["slot_label_size"], number_color, center=True, styled=True)
#[AI] 끝


#[AI: ChatGPT] 시작
class ShopPanel:
    # 상품 데이터가 없는 상점 레이아웃입니다.

    #[AI: Claude] 시작
    # [수정] 구매 버튼 연결: on_buy(구매 때 부를 함수)를 받고, 구매 버튼 클릭 → press_buy
    def __init__(self, on_buy=None):
        # 상점의 모달과 닫기·구매·분류 버튼을 준비합니다.
        self.config = S.UI_LAYOUT["shop"]
        self.modal = Modal()
        self.close = Button(self.config["close"], "X", self.close_shop, skin="common/button")
        self.buy = Button(self.config["buy"], "구매", self.press_buy, skin="common/button", enabled=False)
        self.on_buy = on_buy      # 구매 버튼을 누르면 부를 함수 (고른 상품을 넘겨줌)
        self.selected = None      # 고른 상품 (없으면 None)
    #[AI] 끝
        self.tabs = {}
        self.category = "ability"
        self.items = []
        #[AI: Claude] 시작
        for category, label in (("ability", "능력"),):   # 무기 탭은 없앰
        #[AI] 끝
            self.tabs[category] = Button(self.config["tabs"][category], label,
                                         self.set_category, skin="common/button", click_args=(category,))

    def set_category(self, category):
        # 현재 표시할 상품 분류를 변경합니다. 실제 구매는 수행하지 않습니다.
        self.category = category
        #[AI: Claude] 시작
        self.selected = None      # 탭을 바꾸면 선택 해제
        #[AI] 끝

    #[AI: Claude] 시작
    # 상품 목록·칸 위치·구매 버튼 처리
    def visible_items(self):
        # 지금 탭에 보이는 상품 목록 (분류가 없으면 능력 탭)
        items = []
        for item in self.items:
            if item.get("category", "ability") == self.category:
                items.append(item)
        return items

    def slot_rect(self, index):
        # index번째 상품 칸의 사각형 (그리기와 클릭이 같은 계산을 씀)
        return pygame.Rect(self.config["slot"]).move(0, index * self.config["spacing"])

    def press_buy(self):
        # 구매 버튼: 고른 상품을 PreviewScene에 넘김 (골드 계산은 logic이 함)
        if self.selected is not None and self.on_buy is not None:
            self.on_buy(self.selected)
    #[AI] 끝

    def open_shop(self, items=None):
        # items는 name, category, price, icon, description을 담은 상품 목록입니다.
        if items is None:
            self.items = []
        else:
            self.items = list(items)
        # 상점이 닫혀 있을 때 기본 분류로 열고 효과음을 재생합니다.
        if not self.modal.visible:
            self.category = "ability"
            #[AI: Claude] 시작
            self.selected = None      # 새로 열 때 선택 해제
            #[AI] 끝
            self.modal.open = True
            play_sound("shop_open")

    def close_shop(self):
        # 상점을 닫으며 눌렸던 버튼 상태도 초기화합니다.
        if self.modal.open:
            self.modal.open = False
            self.close.pressed = False
            for button in self.tabs.values():
                button.pressed = False
            play_sound("shop_close")

    def handle_event(self, event):
        # ESC/B 또는 상점 버튼 클릭을 처리합니다.
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_b):
            self.close_shop()
        elif self.modal.ready:
            if self.close.handle_event(event):
                return
            for button in self.tabs.values():
                if button.handle_event(event):
                    return
            #[AI: Claude] 시작
            # 구매 버튼 클릭
            if self.buy.handle_event(event):
                return
            # 상품 칸을 왼쪽 클릭하면 그 상품을 고름
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                items = self.visible_items()
                for index in range(min(len(items), self.config["slot_count"])):
                    if self.slot_rect(index).collidepoint(event.pos):
                        self.selected = items[index]
                        play_sound("click")
                        return
            #[AI] 끝

    def update_shop_ui(self, dt):
        # 상점 페이드와 버튼 호버를 프레임마다 갱신합니다.
        self.modal.update(dt)
        pointer = (-1, -1)
        if self.modal.ready:
            pointer = pointer_position()
        self.close.update(pointer, dt)
        for button in self.tabs.values():
            button.update(pointer, dt)
        #[AI: Claude] 시작
        # 상품을 골랐을 때만 구매 버튼을 켬
        self.buy.enabled = self.selected is not None
        self.buy.update(pointer, dt)
        #[AI] 끝

    def draw_shop_ui(self, surface):
        # 모달 애니메이션을 적용해 상점 전체를 그립니다.
        self.modal.draw(surface, pygame.Rect(self.config["panel"]), self.draw_content)

    def draw_content(self, surface):
        # 상품 슬롯, 상인 일러스트, 설명 패널과 버튼을 배치합니다.
        rect = pygame.Rect(self.config["panel"])
        draw_hud_panel(surface, rect)
        draw_image(surface, "shop/shop_background", rect.inflate(-self.config["background_inset"][0], -self.config["background_inset"][1]))
        draw_image(surface, "character_select/screen_frame", rect)
        portrait = pygame.Rect(self.config["portrait"])
        draw_hud_panel(surface, portrait)
        draw_image(surface, "shop/merchant_portrait", portrait.inflate(-self.config["portrait_inset"][0], -self.config["portrait_inset"][1]), "fit")
        title_x, title_y = self.config["title_pos"]
        draw_text(surface, "상인", (rect.x + title_x, rect.y + title_y), self.config["title_size"], bold=True)
        #[AI: Claude] 시작
        # [수정] 안 쓰는 변수 slot, spacing 삭제 (칸 위치는 slot_rect가 계산)
        count = self.config["slot_count"]
        #[AI] 끝

        #[AI: Claude] 시작
        # [수정] 목록·칸 위치는 visible_items·slot_rect로 (클릭 판정과 같은 계산)
        items = self.visible_items()
        #[AI] 끝
        hovered_item = None
        pointer = pointer_position()

        for index in range(count):
            #[AI: Claude] 시작
            row = self.slot_rect(index)

            # [수정] 고른 상품 칸은 선택 그림으로
            if index < len(items) and items[index] is self.selected:
                draw_hud_panel(surface, row, "shop/slot_selected")
            else:
                draw_hud_panel(surface, row, "shop/slot_normal")
            #[AI] 끝
            if index < len(items):
                item = items[index]
                self.draw_item(surface, row, item)
                if self.modal.ready and row.collidepoint(pointer):
                    hovered_item = item
            
        draw_image(surface, "common/divider", self.config["divider"])
        draw_hud_panel(surface, self.config["details_panel"])
        #[AI: Claude] 시작
        if hovered_item is None:
            hovered_item = self.selected   # 마우스를 안 올렸으면 고른 상품 설명
        #[AI] 끝
        if hovered_item is not None:
            details = pygame.Rect(self.config["details_panel"])
            description = str(hovered_item.get("description", ""))
            lines = wrap_text(description, 17, details.width - 36)
            for index, line in enumerate(lines[:3]):
                draw_text(surface, line, (details.x + 18, details.y + 14 + index * 22), 17, MUTED)
        self.buy.draw(surface)
        self.close.draw(surface)
        for category, button in self.tabs.items():
            button.draw(surface, selected=category == self.category)
    def draw_item(self, surface, row, item):
        # 아이콘 경로는 이미지 폴더 기준이며 확장자가 있어도 됩니다.
        icon = item.get("icon")
        if icon:
            draw_image(surface, icon.removesuffix(".png"), (row.x + 16, row.centery - 16, 32, 32), "fit")
        draw_text(surface, item["name"], (row.x + 62, row.centery), 17, bold=True, anchor="midleft")
        price = item.get("price")
        if price is not None:
            draw_text(surface, f"{price} G", (row.right - 22, row.centery), 17,
                      GOLD, bold=True, anchor="midright")
#[AI] 끝


#[AI: ChatGPT] 시작
class AugmentPanel:
    # 후보 데이터가 없는 증강 선택 레이아웃입니다.

    #[AI: Claude] 시작
    # [수정] on_choose(카드를 고르면 부를 함수)를 받음
    def __init__(self, on_choose=None):
        # 증강 선택 패널의 배치와 닫기 버튼을 준비합니다.
        self.config = S.UI_LAYOUT["augment"]
        self.modal = Modal()
        self.offers = []
        self.on_choose = on_choose   # 카드를 고르면 on_choose(고른 카드)를 부름
    #[AI] 끝
        panel = pygame.Rect(self.config["panel"])
        width, height = self.config["close_size"]
        self.close = Button((panel.right - self.config["close_right"],
                             panel.top + self.config["close_top"], width, height),
                            "X", self.close_augment_selection)

    def open_augment_selection(self, offers=None):
        # offers는 UI에 표시할 순서대로 name, icon, description을 담은 후보 목록입니다.
        if offers is None:
            self.offers = []
        else:
            self.offers = list(offers)
        # 증강 모달을 열도록 표시 상태를 변경합니다.
        self.modal.open = True

    def close_augment_selection(self):
        # 증강 모달을 닫도록 표시 상태를 변경합니다.
        self.modal.open = False

    #[AI: Claude] 시작
    # index번째 카드 사각형 (그리기와 클릭이 같은 계산을 씀)
    def card_rect(self, index):
        return pygame.Rect(self.config["card"]).move(index * self.config["spacing"], 0)
    #[AI] 끝

    def handle_event(self, event):
        # ESC 또는 닫기 버튼으로 증강 화면을 닫습니다.
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close_augment_selection()
        elif self.modal.ready:
            self.close.handle_event(event)
            #[AI: Claude] 시작
            # 카드를 왼쪽 클릭하면 그 증강을 고르고 창을 닫음
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for index, offer in enumerate(self.offers[:self.config["card_count"]]):
                    if self.card_rect(index).collidepoint(event.pos):
                        if self.on_choose is not None:
                            self.on_choose(offer)
                        play_sound("augment_select")
                        self.close_augment_selection()
                        return
            #[AI] 끝

    def update_augment_ui(self, dt):
        # 증강 화면이 열리고 닫히는 애니메이션을 갱신합니다.
        self.modal.update(dt)

    def draw_augment_ui(self, surface):
        # 모달 애니메이션을 적용해 증강 전체 화면을 그립니다.
        self.modal.draw(surface, pygame.Rect(self.config["panel"]), self.draw_content)

    def draw_content(self, surface):
        # 증강 제목, 구분선, 빈 카드 슬롯을 그립니다.
        panel = pygame.Rect(self.config["panel"])
        title = pygame.Rect(self.config["title"])
        draw_image(surface, "augment/augment_background", panel)
        plate = pygame.Rect((0, 0), self.config["title_plate_size"])
        plate.center = title.centerx, title.top + self.config["title_plate_y"]
        draw_image(surface, "augment/selection_title_plate", plate)
        draw_text(surface, "증강 선택", plate.center, self.config["title_size"], INK, center=True, bold=True)
        margin = self.config["divider_margin"]
        draw_image(surface, "common/divider",
                   (panel.left + margin, title.bottom + self.config["divider_gap"], panel.width - margin * 2, 2))
        #[AI: Claude] 시작
        # [수정] 안 쓰는 변수 card, spacing 삭제 (카드 위치는 card_rect가 계산)
        count = self.config["card_count"]
        #[AI] 끝

        for index in range(count):
            #[AI: Claude] 시작
            card_rect = self.card_rect(index)   # [수정] 클릭 판정과 같은 계산
            #[AI] 끝

            draw_image(surface, "augment/card_frame", card_rect)
            if index < len(self.offers):
                self.draw_offer(surface, card_rect, self.offers[index])
        self.close.draw(surface)
    def draw_offer(self, surface, card, offer):
        icon = offer.get("icon")
        if icon:
            icon_rect = pygame.Rect(0, 0, 100, 100)
            icon_rect.midtop = (card.centerx, card.y + 66)
            draw_image(surface, icon.removesuffix(".png"), icon_rect, "fit")
        draw_text(surface, offer["name"], (card.centerx, card.y + 203),
                  24, INK, center=True, bold=True)
        description = str(offer.get("description", ""))
        lines = wrap_text(description, 17, card.width - 72)
        for index, line in enumerate(lines[:3]):
            draw_text(surface, line, (card.centerx, card.y + 250 + index * 23),
                      17, MUTED, center=True, styled=True)
#[AI] 끝


# 게임 진행 화면의 미리보기입니다. 아래 상태는 화면을 확인할 때만 사용합니다.

#[AI: ChatGPT] 시작
class PreviewScene(Scene):
    music_track = "gameplay"

    def __init__(self, app):
        # 선택한 직업에 맞춰 지도, HUD와 각 패널을 준비합니다.
        super().__init__(app)
        self.character = app.selected_character or S.DEFAULT_CHARACTER
        self.profile = S.CHARACTERS[self.character]
        self.position = pygame.Vector2(S.PREVIEW_SPAWN)
        #[AI: Claude] 시작
        # 플레이어 정보는 logic의 직업별 생성 함수로 만듦 (시작 위치 = 거점 옆)
        creators = {"scout": L.create_scout, "tanker": L.create_tanker,
                    "assault": L.Assault.create_assault, "engineer": L.Engineer.create_engineer}
        self.player = creators[self.character](self.position.x, self.position.y)
        #[AI] 끝
        #[AI: Claude] 시작
        # 화면에 날아다니는 총알 목록
        self.bullets = []
        #[AI] 끝
        #[AI: Claude] 시작
        # 총 그림 각도(라디안, 0 = 오른쪽). 마우스가 플레이어 위에 있으면 이전 각도 유지
        self.aim_angle = 0.0
        #[AI] 끝
        #[AI: Claude] 시작
        # 처음 든 총 = 생성 함수가 넣은 current_gun (공격가 gun1·gun2, 정찰가 대쉬 키도 생성 함수에 있음)
        self.gun = self.player["current_gun"]
        #[AI] 끝
        #[AI: Claude] 시작
        # 건축가 수리 준비: 처음부터 바로 쓸 수 있게 마지막 사용 시각을 쿨타임만큼 과거로
        if self.character == "engineer":
            self.player["last_repair_time"] = -L.REPAIR_COOLTIME
        #[AI] 끝
        #[AI: Claude] 시작
        # 맵에 남은 돌 칸 목록: 건축가가 F로 주우면 빠지고, 새 웨이브가 시작되면 다시 채움
        self.stones = list(S.PREVIEW_STONE_CELLS)
        self.stone_wave = 0    # 돌을 마지막으로 채운 웨이브 번호
        #[AI] 끝
        self.elapsed = 0.0
        self.phase = S.PHASE_PREPARE
        self.heli_stage = "idle"
        self.heli_elapsed = 0.0
        self.boarded = False
        #[AI: ChatGPT] 시작
        self.round_number = app.selected_round
        self.result = None
        self.result_elapsed = 0
        #[AI] 끝
        self.values = {
            #[AI: Claude] 시작
            # 체력은 logic 직업 생성 함수의 health 값
            "hp": self.player["health"], "max_hp": self.player["health"], "xp": 0,
            #[AI] 끝
            "required_xp": S.PREVIEW_REQUIRED_XP, "level": 1, "wave": 1,
            #[AI: Claude] 시작
            # 시작 골드는 config START_GOLD
            "gold": S.START_GOLD, "stones": S.PREVIEW_STONES,
            #[AI] 끝
            "can_build": self.profile["build_enable"],
        }
        #[AI: Claude] 시작
        # 게임 진행(쉬는 시간 ↔ 웨이브, 몬스터): 라운드 선택에서 고른 번호 = 스테이지
        self.game = L.Game(self.player, self.values, self.round_number)
        self.phase = self.game.phase
        #[AI] 끝
        self.field = MapView()
        self.hud = HUD()
        #[AI: Claude] 시작
        self.shop = ShopPanel(self.buy_item)   # [수정] 구매 버튼 → self.buy_item(상품)
        #[AI] 끝
        #[AI: Claude] 시작
        self.augment = AugmentPanel(self.choose_augment)   # [수정] 카드 고르면 self.choose_augment(카드)
        self.augments = []   # 가진 증강 이름 목록
        self.game.augments = self.augments   # 피해·명중 증강을 logic의 Game이 같은 목록으로 확인
        #[AI] 끝
        self.pause = PauseMenu(app.settings_menu.show, self.return_to_menu)
        self.hud.update(self.values, 0, snap=True)

    #[AI: Claude] 시작
    # 마우스 방향 발사에 쓰는 카메라·조준 계산
    def get_camera(self):
        """지금 화면 왼쪽 위가 맵의 몇 번째 타일인지 돌려준다. (draw_world와 같은 계산)"""
        view = camera_view(self.position * S.TILE_SIZE)   # 플레이어를 따라가는 화면 범위 (픽셀)
        return (view.x / TILE, view.y / TILE)             # 픽셀 → 타일

    def aim_direction(self, mouse_pos):
        """플레이어에서 마우스 쪽으로 향하는 길이 1짜리 방향. 마우스가 플레이어 위면 None."""
        camera = self.get_camera()
        # 플레이어 위치(타일)를 화면 픽셀로 바꿔 마우스와 같은 좌표로 맞춤
        player_screen = pygame.Vector2(world_to_screen(self.player["x"], self.player["y"], camera))
        direction = pygame.Vector2(mouse_pos) - player_screen   # 플레이어 → 마우스
        if direction.length() == 0:
            return None                                         # 길이 0이면 방향을 정할 수 없음
        return direction.normalize()                            # 길이 1로 맞춤
    #[AI] 끝

    #[AI: Claude] 시작
    def buy_item(self, item):
        if L.buy(self.values, item):
            # 골드를 뺀 뒤 물건 효과 적용 (회복·최대 체력 → values, 이동속도 → player)
            L.use_item(self.values, self.player, item)
            play_sound("purchase")
        else:
            play_sound("error")
    #[AI] 끝

    #[AI: Claude] 시작
    # 경험치 얻기: 몬스터를 잡았을 때 등에서 부름. 레벨업하면 증강 선택 창을 엶
    def gain_xp(self, amount):
        if L.add_xp(self.values, amount):
            play_sound("level_up")
            offers = L.make_augment_offers(self.character, self.augments)
            if offers:   # 이 직업 증강을 다 가졌으면 창을 열지 않음
                self.augment.open_augment_selection(offers)

    # 증강 카드를 골랐을 때: 저장과 효과는 logic이 함
    def choose_augment(self, offer):
        L.choose_augment(self.augments, self.player, offer["name"])
    #[AI] 끝

    def return_to_menu(self):
        # 일시정지 화면에서 메인 메뉴로 전환합니다.
        self.app.change_scene(MainMenuScene, fade=True)

    def close_panels(self):
        # 다른 UI를 시험하기 전에 기존 패널을 닫습니다.
        self.shop.close_shop()
        self.shop.modal.progress = 0
        self.augment.close_augment_selection()
        self.augment.modal.progress = 0

    def preview_shop(self):
        # 빈 상점 UI를 확인할 정비 화면을 엽니다.
        #[AI: Claude] 시작
        # [수정] 쉬는 시간에만 열림 (상인 근처가 아니어도 됨). 웨이브 중이면 오류음
        if not L.can_open_shop(self.game):
            play_sound("error")
            return
        self.close_panels()
        self.shop.open_shop(S.SHOP)   # [수정] config의 상품 목록을 넘김
        #[AI] 끝



    #[AI: ChatGPT] 시작
    def has_ending(self):
        # 엔딩이 켜져 있고 미션에 성공했을 때만 라운드 번호를 확인합니다.
        if not S.ending_story or self.result is not True:
            return False
        return self.round_number == S.ROUND_COUNT
    #[AI] 끝

    def show_result(self, success):
        # 결과 화면과 해당 효과음을 확인합니다.
        self.close_panels()
        self.result = success
        #[AI: ChatGPT] 시작
        self.result_elapsed = 0
        if success and self.round_number < S.ROUND_COUNT:
            next_round = self.round_number + 1
            self.app.unlocked_round = max(self.app.unlocked_round, next_round)
        #[AI] 끝
        if success:
            play_sound("mission_success")
        else:
            play_sound("mission_failure")



    def handle_event(self, event):
        # 열린 패널에 입력을 전달하고 미리보기용 키를 처리합니다.
        settings = self.app.settings_menu
        if settings.modal.visible:
            settings.handle_event(event)
            return
        if self.pause.modal.visible:
            self.pause.handle_event(event)
            return
        if self.result is not None:
            #[AI: ChatGPT] 시작
            if self.has_ending():
                return
            #[AI] 끝
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self.app.change_scene(RoundSelectScene, fade=True)
            return
        if self.augment.modal.visible:
            self.augment.handle_event(event)
            return
        if self.shop.modal.visible:
            self.shop.handle_event(event)
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.pause.show()
        elif event.key == pygame.K_b:
            self.preview_shop()
        #[AI: Claude] 시작
        # R키: 수동 재장전 — logic의 reload 함수를 부름
        elif event.key == pygame.K_r:
            L.reload(self.gun)
        #[AI] 끝
        #[AI: Claude] 시작
        # 정찰가 Q: 대쉬. 시간은 게임 시계 self.elapsed(초)를 씀
        elif event.key == pygame.K_q and self.character == "scout":
            # [수정] 벽 목록을 넘겨 벽 앞에서 멈추게 함
            if L.scout_dash(self.player, self.elapsed, S.MAP_W, S.MAP_H, self.game.walls):
                self.position.update(self.player["x"], self.player["y"])   # 화면·카메라 위치도 맞춤
                play_sound("skill_cast")
            else:
                play_sound("error")                                       # 쿨타임 중
        #[AI] 끝
        #[AI: Claude] 시작
        # 건축가 E: 거점 수리 (계산은 logic의 Engineer.repair_core)
        elif event.key == pygame.K_e and self.character == "engineer":
            if L.Engineer.repair_core(self.game, self.player, self.elapsed):
                play_sound("skill_cast")
            else:
                play_sound("error")          # 쿨타임 중
        #[AI] 끝
        #[AI: Claude] 시작
        # 공격가 Q: grenade 증강 (마우스 방향, 없으면 오른쪽)
        elif event.key == pygame.K_q and self.character == "assault":
            aim = self.aim_direction(pointer_position())
            if aim is None:
                aim = pygame.Vector2(1, 0)
            if L.throw_grenade(self.augments, self.player, self.game, aim.x, aim.y):
                play_sound("skill_cast")
            else:
                play_sound("error")          # 증강이 없거나 쿨타임 중
        # 건축가 Q: master 증강 지뢰 설치
        elif event.key == pygame.K_q and self.character == "engineer":
            if L.place_mine(self.augments, self.player, self.game):
                play_sound("skill_cast")
            else:
                play_sound("error")          # 증강이 없거나 쿨타임·최대 개수
        # 건축가 C키: boom 증강 지뢰 폭파
        elif event.key == pygame.K_c and self.character == "engineer":
            if L.boom_mines(self.augments, self.player, self.game):
                play_sound("skill_cast")
            else:
                play_sound("error")          # 증강이 없거나 쿨타임 중이거나 지뢰가 없음
        # G키: 마우스가 가리키는 칸에 벽 (돌 사용, 건설 가능한 직업만)
        elif event.key == pygame.K_g and self.values["can_build"]:
            camera = self.get_camera()
            mx, my = pointer_position()
            if L.build_wall(self.game, self.values, camera[0] + mx / TILE, camera[1] + my / TILE):
                play_sound("skill_cast")
            else:
                play_sound("error")          # 돌이 모자라거나 그 칸에 벽·거점이 있음
        # 3키: 증강 스킬 (invinc / def_base / doubleup)
        elif event.key == pygame.K_3:
            if L.use_augment_skill(self.augments, self.player):
                play_sound("skill_cast")
            else:
                play_sound("error")
        #[AI] 끝
        elif event.key in (pygame.K_q, pygame.K_e):
            play_sound("skill_cast")
        elif event.key == pygame.K_f:
            if self.heli_stage == "landed":
                self.boarded = True
                self.heli_stage = "departing"
                self.heli_elapsed = 0
                play_sound("heli_board")
                play_sound("heli_depart")
            #[AI: Claude] 시작
            # [수정] 돌 근처에서만 주움 (계산은 logic.pick_stone). 주운 돌은 맵에서 사라짐
            elif self.character == "engineer":
                if L.pick_stone(self.values, self.stones, self.player["x"], self.player["y"]):
                    play_sound("stone_pickup")
                else:
                    play_sound("error")          # 근처에 돌이 없음
            #[AI] 끝

    def update(self, dt):
        # 카메라 이동, 패널과 헬기 애니메이션만 진행합니다.
        self.app.settings_menu.update(dt)
        self.pause.update(dt, active=not self.app.settings_menu.modal.visible)
        self.augment.update_augment_ui(dt)
        self.shop.update_shop_ui(dt)
        blocked = (self.pause.modal.visible or self.app.settings_menu.modal.visible or
                   self.augment.modal.visible or self.shop.modal.visible)
        if not blocked and self.result is None:
            #[AI: Claude] 시작
            # [수정] WASD 입력으로 플레이어 이동 (헬기에 탔거나 창이 비활성이면 움직이지 않음)
            if not self.boarded and pygame.key.get_focused():
                keys = pygame.key.get_pressed()
                direction_x, direction_y = L.move_key_binding(keys)
                # 이동·대각선 보정·맵 경계는 logic의 공용 함수가 처리
                # [수정] 벽 목록을 넘겨 벽을 통과하지 못하게 함
                if L.move_player(self.player, direction_x, direction_y, dt, S.MAP_W, S.MAP_H, self.game.walls):
                    # 화면(카메라·그리기·상인 거리)은 self.position을 쓰므로 같은 값으로 맞춤
                    self.position.update(self.player["x"], self.player["y"])
            #[AI] 끝
            #[AI: Claude] 시작
            # 총알 이동 + 수명 끝났거나 맵 밖이면 제거
            self.bullets = L.update_bullets(self.bullets, dt, S.MAP_W, S.MAP_H)
            #[AI] 끝
            #[AI: Claude] 시작
            # 시간이 있는 증강 효과(doubleup 등) 갱신
            L.update_augments(self.augments, self.player, self.game, dt)   # [수정] 방어막·거점 수리도
            #[AI] 끝
            #[AI: Claude] 시작
            # 총 그림이 마우스 쪽을 보도록 각도 갱신 (발사 방향과 같은 계산)
            aim = self.aim_direction(pointer_position())
            if aim is not None:
                # as_polar()의 각도는 도(degree) → draw_world가 cos·sin에 쓰도록 라디안으로
                self.aim_angle = radians(aim.as_polar()[1])
            #[AI] 끝
            #[AI: Claude] 시작
            # 공격가 무기 교체: 1·2키를 skill_assault로 처리하고, 돌려준 총을 발사에 씀
            # 발사 코드보다 위에 있어야 같은 프레임에 바뀐 총으로 쏨
            # 다른 직업은 gun2 키가 없어 KeyError가 나므로 공격가일 때만 부름
            if self.character == "assault":
                keys = pygame.key.get_pressed()
                old_gun = self.gun                      # 바꾸기 전 총
                self.gun = L.Assault.skill_assault(self.player, keys)
                # burst: 무기를 바꾼 순간 남은 시간을 채움
                # akimbo가 있으면 두 총을 같이 쏘므로 교체해도 아무 변화 없음
                if (self.gun is not old_gun and L.has_augment(self.augments, "burst")
                        and not L.has_augment(self.augments, "akimbo")):
                    self.player["burst_left"] = S.BURST_TIME
            #[AI] 끝
            #[AI: Claude] 시작
            # [수정] 연사·탄·재장전: 계산은 logic.update_and_shoot가 하고 main은 입력만 넘김
            # 방아쇠 = 왼쪽 버튼을 누르고 있고 조준 방향이 있음
            trigger = pygame.mouse.get_pressed()[0] and aim is not None
            # 방향이 없으면 어차피 쏘지 않으므로 아무 값(0, 0)이나 넘김
            if aim is not None:
                dx, dy = aim.x, aim.y
            else:
                dx, dy = 0, 0
            # 누르지 않아도 매 프레임 불러야 발사 대기·재장전 시간이 줄어듦
            bullet = L.update_and_shoot(self.gun, dt, trigger,
                                        self.player["x"], self.player["y"], dx, dy)
            # 쐈으면 총알을 받아 목록에 추가 (못 쐈으면 None)
            if bullet is not None:
                # burst 중이면 쏘는 순간 피해 2배
                if self.player.get("burst_left", 0) > 0:
                    bullet["damage"] *= 2
                # 샷건일 때만 여러 발로 나눔 (logic의 shotgun), 아니면 한 발 그대로
                if self.gun["name"] == "shotgun":
                    self.bullets.extend(L.shotgun(self.gun, bullet))
                else:
                    self.bullets.append(bullet)
            #[AI] 끝
            #[AI: Claude] 시작
            # 증강 akimbo(공격가): 다른 무기도 같이 쏨 (그 총의 연사·탄·재장전은 따로)
            # chargeshot(정찰가): 우클릭을 누르고 있으면 모으고, 떼는 순간 다 모였으면 관통탄
            holding = pygame.mouse.get_pressed()[2] and aim is not None
            if L.update_charge(self.augments, self.player, holding, dt) and aim is not None:
                self.bullets.append(L.make_charge_shot(self.gun, self.player["x"], self.player["y"], dx, dy))
                play_sound("skill_cast")
            if L.has_augment(self.augments, "akimbo") and self.character == "assault":
                if self.gun is self.player["gun1"]:
                    other_gun = self.player["gun2"]
                else:
                    other_gun = self.player["gun1"]
                bullet = L.update_and_shoot(other_gun, dt, trigger,
                                            self.player["x"], self.player["y"], dx, dy)
                if bullet is not None:
                    # 다른 총이 샷건이면 여러 발로 나눔
                    if other_gun["name"] == "shotgun":
                        self.bullets.extend(L.shotgun(other_gun, bullet))
                    else:
                        self.bullets.append(bullet)
            #[AI] 끝
            #[AI: Claude] 시작
            # 게임 진행: 웨이브·몬스터 → 총알 명중 → 골드·경험치 (계산은 logic)
            self.bullets, gold = L.update_game(self.game, self.bullets, dt)
            if gold > 0:
                self.values["gold"] += gold
                self.gain_xp(gold)                    # 경험치 = 잡은 몬스터의 골드
            MS.update(self.game, dt, _volume_gain)    # 몬스터 소리 (효과음 볼륨 따라감)
            self.phase = self.game.phase              # 상인은 쉬는 시간에만 보임
            self.values["wave"] = max(1, self.game.wave)
            #[AI: Claude] 시작
            # 새 웨이브가 시작되면(웨이브 번호가 바뀌면) 돌을 처음 자리로 다시 채움
            if self.game.wave != self.stone_wave:
                self.stone_wave = self.game.wave
                self.stones = list(S.PREVIEW_STONE_CELLS)
            #[AI] 끝
            self.values["boss"] = self.game.boss_bar()   # 보스·무리 체력바 (없으면 None)
            # 승패: 지면 결과 화면, 다섯 웨이브를 깨면 헬기가 내려옴 (F로 타면 성공)
            result = L.game_result(self.game, self.values)
            if result == "lose":
                self.show_result(False)
            elif result == "win" and self.heli_stage == "idle":
                self.heli_stage = "landing"
                self.heli_elapsed = 0
            #[AI] 끝
            self.elapsed += dt
            self.heli_elapsed += dt
            if self.heli_stage == "landing" and self.heli_elapsed >= S.HELI_LANDING_TIME:
                self.heli_stage = "landed"
                self.heli_elapsed = 0
                play_sound("heli_touchdown")
            elif self.heli_stage == "departing" and self.heli_elapsed >= S.HELI_DEPART_TIME:
                #[AI: ChatGPT] 시작
                self.heli_stage = "complete"
                self.show_result(True)
        elif self.has_ending() and self.app.fade_phase is None:
            self.result_elapsed += dt
            if self.result_elapsed >= S.UI_LAYOUT["story"]["ending_success_seconds"]:
                self.app.change_scene(EndingPauseScene, fade=True)
        #[AI] 끝
        #[AI: Claude] 시작
        # 창이 열렸거나 결과 화면이면 몬스터 루프 소리를 끔
        if blocked or self.result is not None:
            MS.silence()
        #[AI] 끝
        self.values["elapsed_time"] = self.elapsed
        self.hud.update(self.values, dt)

    def draw(self, surface):
        # 예시 플레이어와 지도를 그리고 그 위에 HUD·패널을 표시합니다.
        player = [1, self.position.x, self.position.y, self.values["hp"],
                  #[AI: Claude] 시작
                  # [수정] 6번째 값 = 총 그림 각도(라디안), 0.0 고정 → 마우스 방향
                  self.values["max_hp"], self.aim_angle, 1, self.character, 0, 0,
                  #[AI] 끝
                  #[AI: Claude] 시작
                  # [수정] 마지막 값 = 화면에 그릴 무기 이름: 첫 무기 고정 → 지금 든 총 (무기 교체가 그림에도 보이게)
                  self.profile["name"], self.gun["name"]]
                  #[AI] 끝
        stone_hint = None
        if self.character == "engineer" and not self.boarded:
            #[AI: Claude] 시작
            # [수정] 줍기와 같은 계산(logic.nearest_stone)으로, 남은 돌만
            stone_hint = L.nearest_stone(self.stones, self.player["x"], self.player["y"])
            #[AI] 끝
        state = {"players": [player], "phase": self.phase, "helicopter_stage": self.heli_stage,
                 #[AI: Claude] 시작
                 # [수정] 거점 체력: 고정값 → 게임 진행의 실제 값
                 "core_hp": self.game.core_hp, "core_max_hp": S.CORE_HP,
                 #[AI] 끝
                 #[AI: Claude] 시작
                 # [수정] 주운 돌은 안 그림 (남은 돌 목록 self.stones)
                 "boarded": [], "stones": [(x, y, 1) for x, y in self.stones]}
                 #[AI] 끝
        #[AI: Claude] 시작
        # 지뢰: draw_world(draw_battle_objects)가 그리는 형식 (번호, x, y)
        state["mines"] = [(0, mine["x"], mine["y"]) for mine in self.game.mines]
        # 벽: draw_world가 그리는 형식 (번호, 칸 x, 칸 y, 체력, 종류)
        state["structures"] = [(0, int(w.pos.x), int(w.pos.y), w.hp, "wall") for w in self.game.walls]
        #[AI] 끝
        if self.boarded:
            state["boarded"].append(1)
        near_shop = merchant_in_range(self.position * S.TILE_SIZE)
        draw_world(surface, state, 1, self.field, helicopter_elapsed=self.heli_elapsed,
                   merchant_elapsed=self.elapsed,
                   merchant_hint=near_shop, boarding_hint=self.heli_stage == "landed",
                   stone_hint=stone_hint)
        #[AI: Claude] 시작
        # 총알 그리기: 타일 위치를 화면 픽셀로 바꿔 작은 원으로 (HUD보다 먼저 그려 HUD 아래에 깔림)
        camera = self.get_camera()
        #[AI] 끝
        #[AI: Claude] 시작
        # 몬스터: 바닥 표시 → 몸 → 효과 (총알보다 먼저)
        MD.draw_ground(surface, self.game, camera)
        MD.draw_bodies(surface, self.game, camera)
        MD.draw_effects(surface, self.game, camera)
        #[AI] 끝
        #[AI: Claude] 시작
        for bullet in self.bullets:
            radius = 7 if bullet.get("pierce") else 4      # [수정] 관통탄은 크게
            pygame.draw.circle(surface, (255, 230, 80),
                               world_to_screen(bullet["x"], bullet["y"], camera), radius)
        #[AI] 끝
        #[AI: Claude] 시작
        # 보스 예고 원, 알림 문구, 쉬는 시간·웨이브 안내
        MD.draw_overlay(surface, self.game, camera, draw_text)
        #[AI] 끝
        
        skills = []
        for skill in self.profile["skills"]:
            #[AI: Claude] 시작
            # [수정] 쿨타임 중인 스킬은 HUD에서 흐리게 (False)
            ready = True
            if skill == "dash":
                ready = self.elapsed - self.player["last_dash_time"] >= L.dash_cooldown
            # 건축가 수리 쿨타임
            elif skill == "repair":
                ready = self.elapsed - self.player["last_repair_time"] >= L.REPAIR_COOLTIME
            skills.append((skill, ready))
            #[AI] 끝
        #[AI: Claude] 시작
        # 액티브 증강도 고른 순서대로 스킬 칸에 (쿨타임이 남았으면 흐리게)
        for name in self.augments:
            if name in S.ACTIVE_AUGMENTS:
                cooldown_key = S.ACTIVE_AUGMENTS[name]
                skills.append((name, cooldown_key is None or self.player.get(cooldown_key, 0) <= 0))
        #[AI] 끝
            
        self.hud.draw(surface, self.profile["name"], character_id=self.character, skill_slots=skills)
        self.shop.draw_shop_ui(surface)
        self.augment.draw_augment_ui(surface)
        self.pause.draw(surface)
        self.app.settings_menu.draw(surface)
        if self.result is not None:
            layout = S.UI_LAYOUT["result"]
            draw_image(surface, "common/overlay", surface.get_rect(), opacity=layout["overlay_opacity"])
            banner = pygame.Rect((0, 0), S.PREVIEW_RESULT_SIZE)
            banner.center = surface.get_rect().center
            if self.result:
                image = "mission_success"
            else:
                image = "mission_fail"
            draw_image(surface, f"game_over/{image}", banner, "fit")
            #[AI: ChatGPT] 시작
            if not self.has_ending():
                draw_text(surface, "Enter 또는 Esc · 라운드 선택", (banner.centerx, banner.bottom + layout["notice_gap"]),
                          layout["notice_size"], INK, center=True, bold=True)
            #[AI] 끝
#[AI] 끝


# Pygame 창과 위에서 작성한 화면들의 프레임 루프입니다.
class App:
    #[AI: ChatGPT] 시작
    def __init__(self):
        # Pygame 창, 기본 설정, 메인 메뉴와 첫 페이드인을 초기화합니다.
        pygame.init()
        pygame.display.set_caption(S.TITLE)
        # 실행할 때마다 기본 설정에서 시작합니다.
        self.preferences = S.PREFERENCE_DEFAULTS.copy()
        # 씬은 고정 논리 해상도에 그리고 실제 창에는 비율을 유지해 표시합니다.
        self.window_size = S.UI_SIZE
        self.window = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        self.screen = pygame.Surface(S.UI_SIZE).convert()
        if self.preferences["fullscreen"]:
            self.set_fullscreen(True)
        apply_sound_preferences(self.preferences)
        self.settings_menu = SettingsMenu(self)
        self.clock = pygame.time.Clock()
        self.running = True
        # 사용자가 확정한 직업 ID와 페이드가 끝난 후 표시할 씬 생성자
        self.selected_character = None
        #[AI: ChatGPT] 시작
        self.selected_round = 1
        self.unlocked_round = 1
        #[AI] 끝
        self.pending_scene = None
        self.fade_phase = "in"
        self.fade_elapsed = 0.0
        self.scene = MainMenuScene(self)
        # 현재 동작에 연결된 소리를 재생합니다.
        play_music(self.scene.music_track)
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def set_fullscreen(self, enabled):
        # 전체 화면 전환에 성공하면 화면 모드 설정을 갱신합니다.
        was_fullscreen = bool(self.window.get_flags() & pygame.FULLSCREEN)
        if enabled and not was_fullscreen:
            self.window_size = pygame.display.get_window_size()
        try:
            if enabled:
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.window = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        except pygame.error:
            logging.exception("화면 모드 변경 실패")
            return False
        self.preferences["fullscreen"] = enabled
        return True
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def present(self):
        # 비율 고정 영역에 논리 화면을 그린 뒤 창에 표시합니다.
        rect = viewport(self.window.get_size())
        if rect.size == S.UI_SIZE:
            frame = self.screen
        else:
            frame = pygame.transform.smoothscale(self.screen, rect.size)
        if rect.size != self.window.get_size():
            self.window.fill(S.BLACK)
        self.window.blit(frame, rect)
        pygame.display.flip()
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def change_scene(self, scene, *, fade=False):
        # 즉시 표시할 씬 인스턴스 또는 fade=True인 경우 생성자를 받습니다. 반환값은 없습니다.
        if not fade:
            self.settings_menu.finish_drag()
            self.settings_menu.close()
            self.settings_menu.modal.progress = 0
            self.scene = scene
            # 현재 동작에 연결된 소리를 재생합니다.
            play_music(self.scene.music_track)
        elif self.fade_phase is None:
            self.pending_scene = scene
            self.fade_phase = "out"
            self.fade_elapsed = -S.FADE_DELAY
            play_sound("transition")
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def update_fade(self, dt):
        # 프레임 시간 dt(초)로 페이드를 갱신하고 화면이 어두울 때 씬을 교체합니다.
        if self.fade_phase is None:
            return
        self.fade_elapsed += dt
        if self.fade_phase == "out" and self.fade_elapsed >= S.FADE_OUT:
            # 화면이 완전히 어두워진 시점에만 새 씬을 생성합니다.
            self.scene = self.pending_scene(self)
            play_music(self.scene.music_track)
            self.pending_scene = None
            self.fade_phase = "in"
            self.fade_elapsed -= S.FADE_OUT
        elif self.fade_phase == "in" and self.fade_elapsed >= S.FADE_IN:
            self.fade_phase = None
    #[AI] 끝

    #[AI: ChatGPT] 시작
    def draw_fade(self):
        # 현재 전환 진행률에 해당하는 PNG 오버레이를 창에 그립니다. 반환값은 없습니다.
        if self.fade_phase is None:
            return
        # 화면을 닫는 중인지 확인해 페이드 방향을 정합니다.
        fading_out = self.fade_phase == "out"
        if fading_out:
            duration = S.FADE_OUT
        else:
            duration = S.FADE_IN
            
        progress = self.fade_elapsed / duration

        if progress < 0:
            progress = 0

        elif progress > 1:
            progress = 1
            
        # 현재 화면과 게임 진행에서 이 경우에만 다음 처리를 진행합니다.
        if fading_out:
            opacity = progress
        else:
            opacity = 1 - progress
        if opacity:
            draw_image(self.screen, "common/fade", self.screen.get_rect(), opacity=round(opacity * 255))
    #[AI] 끝

    def quit(self):
        # 메인 루프에 정상 종료를 요청합니다.
        self.running = False

    #[AI: ChatGPT] 시작
    def run(self):
        # 종료 요청까지 입력·씬 갱신·렌더링을 반복합니다.
        while self.running:
            dt = self.clock.tick(S.FPS) / 1000  # 지난 프레임부터 걸린 초

            # 1) 키보드·마우스
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                # 페이드 중에는 입력을 막아 같은 버튼이 중복 실행되지 않게 합니다.
                elif self.running and self.fade_phase is None:
                    if hasattr(event, "pos"):
                        event.pos = logical_position(event.pos)
                    self.scene.handle_event(event)
            # 종료 요청이 들어오면 더 이상 프레임을 갱신하지 않습니다.
            if not self.running:
                break

            # 2) 화면 전환 및 현재 씬 상태를 갱신합니다.
            # 3) 이전 프레임을 지운 뒤 새 화면을 그리고 실제 창에 표시합니다.
            self.update_fade(dt)
            self.scene.update(dt)
            self.screen.fill(S.BLACK)
            self.scene.draw(self.screen)
            # 그려진 화면 위에 전환용 페이드를 덧그립니다.
            self.draw_fade()
            self.present()

        # 진행 중인 설정 슬라이더 조작을 마무리합니다.
        self.settings_menu.finish_drag()
        pygame.quit()
        sys.exit()
    #[AI] 끝


if __name__ == "__main__":
    App().run()