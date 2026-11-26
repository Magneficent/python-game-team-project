"""공용 UI 부품 (버튼, 글자 출력)."""

import pygame

from client import settings as S

_fonts = {}


def font(size):
    """크기별 폰트를 한 번만 만들어 재사용."""
    # 한글이 나오려면 한글 폰트가 필요함: 기본 폰트(None)는 한글이 깨짐
    # TODO: assets/fonts에 한글 폰트를 넣고 경로로 바꾸기
    if size not in _fonts:
        _fonts[size] = pygame.font.SysFont("malgungothic", size)
    return _fonts[size]


def draw_text(surface, text, pos, size=24, color=S.WHITE, center=False):
    img = font(size).render(str(text), True, color)
    rect = img.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    surface.blit(img, rect)


class Button:
    def __init__(self, rect, text, on_click):
        self.rect = pygame.Rect(rect)  # (x, y, 가로, 세로)
        self.text = text
        self.on_click = on_click  # 눌렀을 때 부를 함수 (괄호 없이 넘김)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.on_click()

    def draw(self, surface):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surface, S.BLUE if hover else S.GRAY, self.rect, border_radius=8)
        draw_text(surface, self.text, self.rect.center, 24, S.WHITE, center=True)
