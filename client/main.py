"""클라이언트 시작 파일.

실행: 저장소 맨 위 폴더에서
    python -m client.main

App이 pygame 창, 네트워크, 현재 씬을 가지고 메인 루프를 돈다.
매 프레임: 입력 처리 -> 서버 메시지 처리 -> update -> draw
"""

import sys

import pygame

from client import settings as S
from client.network import Network
from client.scenes import MainMenuScene
from common import protocol as P


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(S.TITLE)
        self.screen = pygame.display.set_mode((S.SCREEN_W, S.SCREEN_H))
        self.clock = pygame.time.Clock()
        self.net = Network()
        self.my_id = None  # welcome으로 받은 내 플레이어 id
        self.running = True
        self.scene = MainMenuScene(self)

    def change_scene(self, scene):
        self.scene = scene

    def connect(self, host):
        """서버 접속. 성공하면 True."""
        try:
            self.net.connect(host)
            return True
        except OSError as e:
            print("[client] 접속 실패:", e)
            return False

    def quit(self):
        self.running = False

    def run(self):
        while self.running:
            dt = self.clock.tick(S.FPS) / 1000  # 지난 프레임부터 걸린 초

            # 1) 키보드·마우스
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.scene.handle_event(event)

            # 2) 서버 메시지 (welcome처럼 모든 씬에 공통인 것은 여기서)
            for msg in self.net.poll():
                if msg["type"] == P.WELCOME:
                    self.my_id = msg.get("id")
                elif msg["type"] == "disconnected":
                    pass  # TODO: 연결 끊김 안내 후 메인 메뉴로
                self.scene.on_message(msg)

            # 3) 계산, 4) 그리기
            self.scene.update(dt)
            self.screen.fill(S.BLACK)
            self.scene.draw(self.screen)
            pygame.display.flip()

        self.net.close()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    App().run()
