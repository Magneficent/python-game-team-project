"""클라이언트 통신: 서버 접속, 입력 보내기, 상태 받기 (🎮 클라이언트팀)"""

import socket

from common import protocol


class ServerConnection:
    def __init__(self, host, port):
        # 서버에 TCP 로 접속 (서버가 안 켜져 있으면 ConnectionRefusedError)
        self.sock = socket.create_connection((host, port))
        self.reader = self.sock.makefile("rb")  # 한 줄(메시지 하나)씩 읽기용

    def send(self, message):
        self.sock.sendall(protocol.encode(message))

    def receive(self):
        # 서버가 보낸 메시지 한 개를 받는다 (올 때까지 기다림)
        line = self.reader.readline()
        return protocol.decode(line) if line else None

    def join(self, name):
        # join 을 보내고 welcome 응답에서 내 번호를 꺼낸다
        self.send({"type": protocol.JOIN, "name": name})
        reply = self.receive()
        return reply["player_id"] if reply and reply.get("type") == protocol.WELCOME else None

    def send_input(self, keys):
        self.send({"type": protocol.INPUT, "keys": keys})

    def leave(self):
        self.send({"type": protocol.LEAVE})
        self.sock.close()
