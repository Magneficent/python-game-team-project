#스타일 정리(2026-12-07): 주석은 #에 붙여 한 줄로, f-string은 format으로 바꿈
#게임 서버 (네트워크 담당)

import socket
import threading
import time
import traceback

from common import config as C
from common import protocol as P
from server.game import Game, GameError


def lan_addresses():
    #다른 PC가 접속할 때 입력할 이 PC의 IP 목록 (같은 공유기 안)
    addrs = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addrs.add(info[4][0])
    except OSError:
        pass
    try: #실제로 밖으로 나가는 인터페이스의 IP (패킷은 보내지 않음)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            addrs.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(a for a in addrs if not a.startswith("127."))


class Server:
    def __init__(self, host=P.HOST, port=P.PORT, game=None):
        self.host = host
        self.port = port
        self.game = game or Game()
        self.lock = threading.Lock() #game과 clients를 보호하는 잠금
        #보내기 잠금: 여러 스레드가 한 소켓에 동시에 보내 메시지가 섞이지 않게
        self.send_lock = threading.RLock()
        self.clients = {} #player_id -> socket
        self.next_id = 1 #접속 순서대로 붙이는 번호
        self.running = True

        #받은 메시지 type -> 처리 함수 연결표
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
            #TODO: RESUME, DELETE_SAVE, UPLOAD_SAVE (저장·이어하기)
        }

    #시작
    def start(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        #SO_REUSEADDR는 안 씀: 윈도우에서 서버 두 개가 같은 포트에 뜰 수 있음
        listener.bind((self.host, self.port))
        listener.listen()
        self.listener = listener
        print("[server] {}:{} 에서 대기 중 (Ctrl+C로 종료)".format(self.host, self.port))
        for ip in lan_addresses():
            print("[server] 다른 PC에서는 이 주소로 접속: {}".format(ip))

        threading.Thread(target=self.game_loop, daemon=True).start()

        try:
            while self.running:
                sock, addr = listener.accept()
                #작은 메시지를 모으지 않고 바로 보냄 (실시간 게임용)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                threading.Thread(
                    target=self.client_loop, args=(sock, addr), daemon=True
                ).start()
        except KeyboardInterrupt:
            print("\n[server] 종료")
        finally:
            self.running = False
            listener.close()

    #접속자 한 명을 담당하는 스레드
    def client_loop(self, sock, addr):
        with self.lock:
            pid = self.next_id
            self.next_id += 1
            self.clients[pid] = sock
        print("[server] 접속 {} -> id {}".format(addr, pid))

        try:
            while self.running:
                try:
                    msg = P.recv_msg(sock)
                except (ValueError, UnicodeDecodeError):
                    #형식이 잘못된 메시지는 알려 주고 계속 받는다
                    self.send(pid, {"type": P.ERROR, "code": P.ERR_BAD_MESSAGE})
                    continue
                if msg is None: #상대가 연결을 끊음
                    break
                self.handle(pid, msg)
        except OSError:
            pass #연결이 강제로 끊긴 경우
        finally:
            with self.lock:
                self.clients.pop(pid, None)
                self.game.on_disconnect(pid)
            sock.close()
            print("[server] 연결 종료 id {}".format(pid))
            self.flush()

    def handle(self, pid, msg):
        #받은 메시지 하나를 처리한다
        mtype = msg.get("type")

        #ping은 게임 상태와 무관하므로 바로 응답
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
                #게임 규칙상 거절: 코드만 보내고 문구는 클라이언트가 정함
                self.game.to(pid, {"type": P.ERROR, "code": e.code, "req": mtype})
            except Exception: #noqa: BLE001 - 이상한 메시지 하나로 접속자 스레드가 죽지 않게
                traceback.print_exc()
                self.game.to(pid, {"type": P.ERROR, "code": P.ERR_BAD_MESSAGE, "req": mtype})
        self.flush()

    #게임 루프
    def game_loop(self):
        dt = 1 / P.TICK_RATE
        next_tick = time.perf_counter()
        while self.running:
            with self.lock:
                try:
                    self.game.update(dt)
                except Exception: #noqa: BLE001 - 버그 하나로 게임 루프 스레드가 멈추지 않게
                    traceback.print_exc()
                    self.game.take_outbox() #반쯤 만들어진 메시지는 버림
            self.flush()

            #처리 시간을 빼고 남은 만큼만 쉼 (틱 간격 유지)
            next_tick += dt
            delay = next_tick - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                next_tick = time.perf_counter() #너무 밀리면 다시 맞춤

    #보내기
    def flush(self):
        #game.outbox에 쌓인 메시지를 lock 밖에서 보낸다
        with self.send_lock:
            with self.lock:
                out = self.game.take_outbox()
                targets = dict(self.clients)
            for target, msg in out:
                data = P.encode_msg(msg) #모두에게 보낼 때도 JSON 변환은 한 번만
                for pid in (targets if target is None else (target,)): #None = 모두에게
                    self._send_bytes(targets.get(pid), data)

    def send(self, pid, msg, targets=None):
        #메시지 하나를 바로 보냄 (ping 응답 등)
        with self.send_lock:
            self._send_bytes((targets or self.clients).get(pid), P.encode_msg(msg))

    def _send_bytes(self, sock, data):
        if sock is None:
            return
        try:
            sock.sendall(data)
        except OSError:
            pass #끊긴 소켓은 client_loop가 정리함


if __name__ == "__main__":
    Server().start()
