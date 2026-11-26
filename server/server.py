"""게임 서버 (네트워크 담당).

실행: 저장소 맨 위 폴더에서
    python -m server.server

구조
- accept 스레드: 새 접속을 받아 접속자마다 client_loop 스레드를 만든다.
- client_loop: 그 접속자의 메시지를 받아 handle()로 넘긴다.
- game_loop: TICK_RATE마다 game.update()를 부르고 결과를 보낸다.
- 게임 규칙(계산)은 game.py에 두고, 이 파일은 주고받기만 한다.
- 공유 상태는 lock 안에서만 바꾸고, 소켓 전송은 lock 밖에서 한다
  (느린 클라이언트 하나 때문에 전체가 멈추지 않게).
"""

import socket
import threading
import time

from common import protocol as P
from server.game import Game, GameError


class Server:
    def __init__(self, host=P.HOST, port=P.PORT):
        self.host = host
        self.port = port
        self.game = Game()
        self.lock = threading.Lock()  # game과 clients를 보호하는 잠금
        self.clients = {}  # player_id -> socket
        self.next_id = 1  # 접속 순서대로 붙이는 번호
        self.running = True

        # 받은 메시지 type -> 처리 함수 연결표
        # 새 메시지를 만들면 여기에 한 줄 추가하고 game.py에 처리 메서드를 만든다.
        self.handlers = {
            P.JOIN: self.game.on_join,
            P.LEAVE: self.game.on_leave,
            P.SELECT_CHARACTER: self.game.on_select_character,
            P.READY: self.game.on_ready,
            P.INPUT: self.game.on_input,
            P.SKILL: self.game.on_skill,
            P.BUILD: self.game.on_build,
            P.INTERACT: self.game.on_interact,
            P.BUY: self.game.on_buy,
            P.CHOOSE_AUGMENT: self.game.on_choose_augment,
            P.REROLL_AUGMENT: self.game.on_reroll_augment,
            P.USE_ITEM: self.game.on_use_item,
            # TODO: RESUME, DELETE_SAVE, UPLOAD_SAVE (저장·이어하기)
        }

    # ------------------------------------------------------------
    # 시작
    # ------------------------------------------------------------
    def start(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # 서버를 껐다 바로 켜도 "포트 사용 중" 오류가 나지 않게
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((self.host, self.port))
        listener.listen()
        print(f"[server] {self.host}:{self.port} 에서 대기 중 (Ctrl+C로 종료)")

        threading.Thread(target=self.game_loop, daemon=True).start()

        try:
            while self.running:
                sock, addr = listener.accept()
                # 작은 메시지를 모으지 않고 바로 보냄 (실시간 게임용)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                threading.Thread(
                    target=self.client_loop, args=(sock, addr), daemon=True
                ).start()
        except KeyboardInterrupt:
            print("\n[server] 종료")
        finally:
            self.running = False
            listener.close()

    # ------------------------------------------------------------
    # 접속자 한 명을 담당하는 스레드
    # ------------------------------------------------------------
    def client_loop(self, sock, addr):
        with self.lock:
            pid = self.next_id
            self.next_id += 1
            self.clients[pid] = sock
        print(f"[server] 접속 {addr} -> id {pid}")

        try:
            while self.running:
                try:
                    msg = P.recv_msg(sock)
                except (ValueError, UnicodeDecodeError):
                    # 형식이 잘못된 메시지는 알려 주고 계속 받는다
                    self.send(pid, {"type": P.ERROR, "code": P.ERR_BAD_MESSAGE})
                    continue
                if msg is None:  # 상대가 연결을 끊음
                    break
                self.handle(pid, msg)
        except OSError:
            pass  # 연결이 강제로 끊긴 경우
        finally:
            with self.lock:
                self.clients.pop(pid, None)
                self.game.on_disconnect(pid)
            sock.close()
            print(f"[server] 연결 종료 id {pid}")
            self.flush()

    def handle(self, pid, msg):
        """받은 메시지 하나를 처리한다."""
        mtype = msg.get("type")

        # ping은 게임 상태와 무관하므로 바로 응답
        if mtype == P.PING:
            self.send(pid, {"type": P.PONG, "t": msg.get("t")})
            return

        handler = self.handlers.get(mtype)
        if handler is None:
            self.send(pid, {"type": P.ERROR, "code": P.ERR_BAD_MESSAGE})
            return

        with self.lock:
            try:
                handler(pid, msg)
            except GameError as e:
                # 게임 규칙상 거절: 코드만 보내고 문구는 클라이언트가 정함
                self.game.to(pid, {"type": P.ERROR, "code": e.code})
        self.flush()

    # ------------------------------------------------------------
    # 게임 루프
    # ------------------------------------------------------------
    def game_loop(self):
        dt = 1 / P.TICK_RATE
        next_tick = time.perf_counter()
        while self.running:
            with self.lock:
                self.game.update(dt)
            self.flush()

            # 처리 시간을 빼고 남은 만큼만 쉼 (틱 간격 유지)
            next_tick += dt
            delay = next_tick - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                next_tick = time.perf_counter()  # 너무 밀리면 다시 맞춤

    # ------------------------------------------------------------
    # 보내기
    # ------------------------------------------------------------
    def flush(self):
        """game.outbox에 쌓인 메시지를 lock 밖에서 보낸다."""
        with self.lock:
            out = self.game.take_outbox()
            targets = dict(self.clients)
        for target, msg in out:
            if target is None:  # None = 모두에게
                for pid in targets:
                    self.send(pid, msg, targets)
            else:
                self.send(target, msg, targets)

    def send(self, pid, msg, targets=None):
        sock = (targets or self.clients).get(pid)
        if sock is None:
            return
        try:
            P.send_msg(sock, msg)
        except OSError:
            pass  # 끊긴 소켓은 client_loop가 정리함


if __name__ == "__main__":
    Server().start()
