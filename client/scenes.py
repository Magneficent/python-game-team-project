"""화면(씬) 모음. 화면 하나 = 클래스 하나.

모든 씬은 같은 메서드 4개를 가진다:
- handle_event(event): 키보드·마우스 입력
- on_message(msg): 서버에서 온 메시지
- update(dt): 매 프레임 계산 (dt = 지난 프레임부터 걸린 초)
- draw(surface): 그리기

씬을 바꿀 때는 self.app.change_scene(새 씬) 을 부른다.
"""

import pygame

from client import renderer
from client import settings as S
from client.ui import Button, draw_text
from common import protocol as P


class Scene:
    """모든 씬의 부모 클래스."""

    def __init__(self, app):
        self.app = app  # main.py의 App (네트워크, 씬 바꾸기 등에 접근)

    def handle_event(self, event):
        pass

    def on_message(self, msg):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


class MainMenuScene(Scene):
    """메인 메뉴: 게임시작 / 멀티플레이 / 끝내기."""

    def __init__(self, app):
        super().__init__(app)
        cx = S.SCREEN_W // 2 - 100
        self.buttons = [
            Button((cx, 260, 200, 50), "게임 시작", self.start_single),
            Button((cx, 330, 200, 50), "멀티플레이", self.start_multi),
            Button((cx, 400, 200, 50), "끝내기", self.app.quit),
        ]

    def start_single(self):
        # TODO: 내 PC에서 서버를 띄우고 127.0.0.1로 접속
        pass

    def start_multi(self):
        # TODO: 서버 주소 입력 화면 -> self.app.connect(주소) -> join 보내기
        pass

    def handle_event(self, event):
        for b in self.buttons:
            b.handle_event(event)

    def draw(self, surface):
        draw_text(surface, S.TITLE, (S.SCREEN_W // 2, 150), 40, center=True)
        for b in self.buttons:
            b.draw(surface)


class LobbyScene(Scene):
    """캐릭터 선택·준비 화면."""

    def __init__(self, app):
        super().__init__(app)
        self.players = []  # lobby 메시지로 받은 목록

    def on_message(self, msg):
        if msg["type"] == P.LOBBY:
            # TODO: 플레이어 목록·캐릭터·준비 상태 갱신
            pass
        elif msg["type"] == P.STAGE_START:
            self.app.change_scene(GameScene(self.app))

    def draw(self, surface):
        draw_text(surface, "캐릭터 선택", (S.SCREEN_W // 2, 60), 36, center=True)
        # TODO: 캐릭터 4종, 준비 버튼, 다른 플레이어 목록


class GameScene(Scene):
    """전투 대기·전투·보스전 화면."""

    def __init__(self, app):
        super().__init__(app)
        self.state = None  # 가장 최근 state 메시지
        self.my_status = None  # 가장 최근 my_status 메시지
        self.effects = renderer.Effects()  # event 메시지 연출 (피해 숫자, 폭발 등)

    def handle_event(self, event):
        # TODO: Q·E 스킬, 건축, 상호작용 키
        pass

    def on_message(self, msg):
        t = msg["type"]
        if t == P.STATE:
            self.state = msg
        elif t == P.EVENT:
            # 몬스터 관련(피해 숫자, 폭발, 저격 궤적, 사망 모션, 알림)은 Effects가 처리
            # TODO: 골드 획득 등 다른 이펙트
            self.effects.add_event(msg)
        elif t == P.MY_STATUS:
            self.my_status = msg
        elif t == P.SHOP:
            self.app.change_scene(ShopScene(self.app))
        elif t == P.GAME_OVER:
            pass  # TODO: 결과 화면

    def update(self, dt):
        # TODO: WASD·마우스 상태를 읽어 바뀌었을 때 input 메시지 보내기
        #       self.app.net.send({"type": P.INPUT, ...})
        self.effects.update(dt)

    def draw(self, surface):
        if self.state:
            renderer.draw_world(surface, self.state, self.app.my_id)
            self.effects.draw(surface)
            renderer.draw_hud(surface, self.state, self.my_status)


class ShopScene(Scene):
    """상점·증강 선택 화면."""

    def on_message(self, msg):
        if msg["type"] == P.AUGMENT_OFFER:
            pass  # TODO: 증강 카드 3장 표시
        elif msg["type"] == P.STAGE_START:
            self.app.change_scene(GameScene(self.app))

    def draw(self, surface):
        draw_text(surface, "상점", (S.SCREEN_W // 2, 60), 36, center=True)
        # TODO: 보유 골드, 강화 항목, 구매 버튼(buy), 증강 카드(choose_augment, reroll_augment)
