"""서버–클라이언트 통신 규약

메시지 하나 = JSON 한 줄 (끝에 줄바꿈 \\n)
⚠️ 이 파일을 바꾸는 PR은 서버팀·클라이언트팀 각 1명씩 승인해야 merge 합니다.
"""

import json

# 메시지 종류 (type 값)
JOIN = "join"            # 클라 → 서버: 접속 직후 {"type": "join", "name": "철수"}
WELCOME = "welcome"      # 서버 → 클라: join 응답 {"type": "welcome", "player_id": 1}
INPUT = "input"          # 클라 → 서버: 키 입력 {"type": "input", "keys": ["left", "jump"]}
STATE = "state"          # 서버 → 클라: 게임 상태 {"type": "state", "players": [...], ...}
GAME_OVER = "game_over"  # 서버 → 클라: 게임 종료 {"type": "game_over", "winner": 1}
LEAVE = "leave"          # 클라 → 서버: 나가기 {"type": "leave"}


def encode(message: dict) -> bytes:
    """딕셔너리를 보낼 수 있는 bytes(JSON 한 줄)로 바꾼다."""
    return (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")


def decode(line: bytes) -> dict:
    """받은 한 줄(bytes)을 딕셔너리로 바꾼다."""
    return json.loads(line.decode("utf-8"))
