"""서버와 클라이언트가 함께 쓰는 통신 규약.

- 메시지 하나 = [4바이트 길이(빅엔디언 unsigned int)] + [JSON 본문(UTF-8)]
- 모든 메시지는 dict이고 "type" 키로 종류를 구분한다.
- 이 파일을 바꿀 때는 서버 담당 1명 + 클라이언트 담당 1명이 확인한다.
- 메시지 이름·필드의 원본은 노션 「서버 설계서」의 메시지 명세다.
"""

import json
import struct

# ---------------------------------------------------------------
# 설정값 (임시값: 팀에서 확정되면 바꾼다)
# ---------------------------------------------------------------
HOST = "0.0.0.0"  # 서버가 기다릴 주소 (모든 네트워크 카드)
PORT = 5555  # 서버 포트
MAX_PLAYERS = 4  # 최대 접속 인원
TICK_RATE = 30  # 서버 게임 루프 횟수 (초당)
GAME_VERSION = "0.1.0"  # 서버·클라 버전이 다르면 접속을 거절할 때 사용

# 길이 머리말: "!I" = 네트워크 바이트 순서(빅엔디언) 4바이트 정수
_HEADER = struct.Struct("!I")
MAX_MSG_SIZE = 1024 * 1024  # 이보다 큰 메시지는 잘못된 것으로 보고 연결을 끊음

# ---------------------------------------------------------------
# 클라이언트 -> 서버 메시지 type
# ---------------------------------------------------------------
JOIN = "join"  # 접속 요청 {name, uid, version}
LEAVE = "leave"  # 나가기
PING = "ping"  # 연결 확인 {t}
SELECT_CHARACTER = "select_character"  # 캐릭터 선택 {character}
READY = "ready"  # 준비 {ready: bool}
RESUME = "resume"  # 이어하기
DELETE_SAVE = "delete_save"  # 저장 삭제
UPLOAD_SAVE = "upload_save"  # 저장 데이터 올리기
INPUT = "input"  # 이동·조준·사격 입력 {seq, move_x, move_y, aim, fire}
SKILL = "skill"  # 스킬 사용 {seq, slot}
BUILD = "build"  # 건축 {seq, kind, x, y}
INTERACT = "interact"  # 채집·상자·수리 {seq, target}
BUY = "buy"  # 상점 구매 {seq, item}
CHOOSE_AUGMENT = "choose_augment"  # 증강 선택 {seq, index}
REROLL_AUGMENT = "reroll_augment"  # 증강 카드 다시 뽑기 {seq, index}
USE_ITEM = "use_item"  # 아이템 사용 {seq, item}

CLIENT_TYPES = {
    JOIN, LEAVE, PING, SELECT_CHARACTER, READY, RESUME, DELETE_SAVE,
    UPLOAD_SAVE, INPUT, SKILL, BUILD, INTERACT, BUY, CHOOSE_AUGMENT,
    REROLL_AUGMENT, USE_ITEM,
}  # fmt: skip

# ---------------------------------------------------------------
# 서버 -> 클라이언트 메시지 type
# ---------------------------------------------------------------
WELCOME = "welcome"  # 접속 성공 {id, ...}
LOBBY = "lobby"  # 로비 상태 (플레이어 목록, 캐릭터, 준비)
STATE = "state"  # 게임 상태 (TICK_RATE마다)
EVENT = "event"  # 한 번만 일어나는 사건 {kind, ...}
STAGE_START = "stage_start"  # 스테이지 시작
SHOP = "shop"  # 상점 단계
GAME_OVER = "game_over"  # 게임 종료
PONG = "pong"  # ping 응답 {t}
REJECTED = "rejected"  # 접속 거절 {code} (보낸 뒤 연결 종료)
ERROR = "error"  # 요청 거절 {code}
SAVE_REQUEST = "save_request"  # 저장 데이터 요청
SAVE_SYNC = "save_sync"  # 저장 데이터 전달
MY_STATUS = "my_status"  # 본인 상태 (골드·강화·아이템)
AUGMENT_OFFER = "augment_offer"  # 증강 후보 {cards, reroll_tickets}

SERVER_TYPES = {
    WELCOME, LOBBY, STATE, EVENT, STAGE_START, SHOP, GAME_OVER, PONG,
    REJECTED, ERROR, SAVE_REQUEST, SAVE_SYNC, MY_STATUS, AUGMENT_OFFER,
}  # fmt: skip

# ---------------------------------------------------------------
# 에러 코드 (임시: 노션 에러 코드 DB와 맞출 것)
# 서버는 코드만 보내고, 화면에 보일 문구는 클라이언트가 정한다.
# ---------------------------------------------------------------
ERR_BAD_MESSAGE = "BAD_MESSAGE"  # 형식이 잘못된 메시지
ERR_VERSION = "VERSION_MISMATCH"  # 버전이 다름
ERR_ROOM_FULL = "ROOM_FULL"  # 방이 가득 참
ERR_NAME = "INVALID_NAME"  # 이름 규칙 위반
ERR_WRONG_PHASE = "WRONG_PHASE"  # 지금 단계에서 할 수 없는 요청
ERR_NOT_ENOUGH_GOLD = "NOT_ENOUGH_GOLD"  # 골드 부족


# ---------------------------------------------------------------
# 메시지 보내기 / 받기
# ---------------------------------------------------------------
def encode_msg(msg):
    """dict -> 보낼 바이트 (길이 머리말 + JSON)."""
    # separators로 공백을 없애 크기를 줄임, ensure_ascii=False로 한글을 그대로 보냄
    body = json.dumps(msg, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return _HEADER.pack(len(body)) + body


def send_msg(sock, msg):
    """소켓으로 메시지 하나를 보낸다. sendall은 전부 보낼 때까지 반복한다."""
    sock.sendall(encode_msg(msg))


def _recv_exact(sock, n):
    """정확히 n바이트를 받는다. 상대가 연결을 끊으면 None."""
    # TCP는 메시지 경계가 없어서 recv가 n보다 적게 줄 수 있으므로 모일 때까지 반복
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def recv_msg(sock):
    """메시지 하나를 받아 dict로 돌려준다. 연결이 끊기면 None."""
    header = _recv_exact(sock, _HEADER.size)
    if header is None:
        return None
    (length,) = _HEADER.unpack(header)
    if length > MAX_MSG_SIZE:
        raise ValueError(f"메시지가 너무 큼: {length} bytes")
    body = _recv_exact(sock, length)
    if body is None:
        return None
    msg = json.loads(body.decode("utf-8"))
    if not isinstance(msg, dict) or "type" not in msg:
        raise ValueError("type이 없는 메시지")
    return msg
