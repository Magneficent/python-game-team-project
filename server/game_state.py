"""게임 상태: 플레이어·적 위치, 점수 등 (🖥️ 서버팀)

판정은 서버가 한다. 클라이언트는 서버가 보내 준 이 상태를 그리기만 한다.
"""


class GameState:
    def __init__(self):
        self.players = {}   # player_id → {"name": ..., "x": ..., "y": ...}
        self.enemies = []   # TODO(서버팀): 적 정보
        self.score = 0
        self._next_id = 1

    def add_player(self, name):
        # 새 플레이어에게 번호를 붙여 저장하고 번호를 돌려준다
        player_id = self._next_id
        self._next_id += 1
        self.players[player_id] = {"name": name, "x": 100, "y": 100}
        return player_id

    def remove_player(self, player_id):
        self.players.pop(player_id, None)

    def to_message(self):
        # 클라이언트에게 보낼 state 메시지 형태로 변환
        return {
            "type": "state",
            "players": [{"id": pid, **info} for pid, info in self.players.items()],
            "enemies": self.enemies,
            "score": self.score,
        }
