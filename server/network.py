"""서버 통신: 클라이언트 접속 받기, 메시지 주고받기 (🖥️ 서버팀)

1주차 목표용 최소 버전입니다.
- 클라이언트가 join 을 보내면 welcome 으로 답한다.
- 클라이언트마다 스레드 하나로 처리한다.
"""

import socket
import threading

from common import protocol
from server.game_state import GameState


class GameServer:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.state = GameState()
        self.lock = threading.Lock()  # 여러 스레드가 동시에 상태를 바꾸지 않도록 잠금

    def run(self):
        # TCP 서버 소켓을 열고 접속을 계속 기다린다
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((self.host, self.port))
            server_socket.listen()
            # Windows 에서는 accept() 로 기다리는 동안 Ctrl + C 가 안 먹으므로 1초마다 깨어나게 함
            server_socket.settimeout(1.0)
            print(f"[서버] {self.host}:{self.port} 에서 접속 대기 중... (종료: Ctrl + C)")

            while True:
                try:
                    conn, addr = server_socket.accept()
                except socket.timeout:
                    continue  # 접속이 없으면 다시 기다림 (이 사이에 Ctrl + C 처리됨)
                conn.settimeout(None)  # 접속한 클라이언트와는 시간 제한 없이 통신
                # 접속한 클라이언트는 별도 스레드에서 처리
                threading.Thread(
                    target=self.handle_client, args=(conn, addr), daemon=True
                ).start()

    def handle_client(self, conn, addr):
        print(f"[서버] 접속: {addr}")
        player_id = None
        with conn:
            # makefile 을 쓰면 한 줄(메시지 하나)씩 읽을 수 있다
            reader = conn.makefile("rb")
            for line in reader:
                message = protocol.decode(line)
                msg_type = message.get("type")

                if msg_type == protocol.JOIN:
                    with self.lock:
                        player_id = self.state.add_player(message.get("name", "이름없음"))
                    conn.sendall(protocol.encode({"type": protocol.WELCOME, "player_id": player_id}))
                    print(f"[서버] {message.get('name')} 입장 → player_id={player_id}")

                elif msg_type == protocol.INPUT:
                    # TODO(서버팀): 입력을 게임 상태에 반영 (server/logic.py)
                    pass

                elif msg_type == protocol.LEAVE:
                    break

        # 연결이 끊기면 플레이어 정보 삭제
        if player_id is not None:
            with self.lock:
                self.state.remove_player(player_id)
        print(f"[서버] 접속 종료: {addr}")
