"""서버와 통신 (클라이언트 쪽).

- 받기는 별도 스레드에서 하고, 받은 메시지는 큐에 넣는다.
- pygame 메인 루프는 매 프레임 poll()로 큐를 비우기만 한다
  (recv가 기다리는 동안 화면이 멈추지 않게).
"""

import queue
import socket
import threading

from common import protocol as P


class Network:
    def __init__(self):
        self.sock = None
        self.inbox = queue.Queue()  # 받은 메시지
        self.connected = False

    def connect(self, host, port=P.PORT, timeout=3):
        """서버에 연결. 실패하면 OSError가 난다."""
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(None)  # 연결 후에는 기다림 제한 없음
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.connected = True
        threading.Thread(target=self._recv_loop, daemon=True).start()

    def _recv_loop(self):
        try:
            while True:
                msg = P.recv_msg(self.sock)
                if msg is None:
                    break
                self.inbox.put(msg)
        except (OSError, ValueError):
            pass
        self.connected = False
        # 연결이 끊긴 것을 메인 루프에 알리는 가짜 메시지
        self.inbox.put({"type": "disconnected"})

    def send(self, msg):
        if not self.connected:
            return
        try:
            P.send_msg(self.sock, msg)
        except OSError:
            self.connected = False

    def poll(self):
        """지금까지 받은 메시지를 모두 꺼내 리스트로 돌려준다."""
        msgs = []
        while True:
            try:
                msgs.append(self.inbox.get_nowait())
            except queue.Empty:
                return msgs

    def close(self):
        self.connected = False
        if self.sock:
            self.sock.close()
