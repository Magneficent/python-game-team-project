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
# 몬스터 (MOSTER_TEST/몬스터_통신_형식_초안.pdf 기준, 검토 전 초안)
# 좌표·거리는 타일 단위, 각도는 도(0 = 오른쪽, 시계 방향)
# ---------------------------------------------------------------
# state.monsters 한 줄: [id, kind, x, y, hp, flags, aim]
MK_BASE_MELEE = "base_melee"  # 거점 근거리 기본형
MK_ARMORED = "armored"  # 장갑형
MK_TRANSPORT = "transport"  # 수송형
MK_BASE_RANGED = "base_ranged"  # 거점 원거리 기본형
MK_ARTILLERY = "artillery"  # 포격형
MK_SNIPER = "sniper"  # 저격형
MK_PLAYER_MELEE = "player_melee"  # 플레이어 근거리 기본형
MK_SUICIDE = "suicide"  # 자폭형
MK_BREAKER = "breaker"  # 돌파형
MK_PLAYER_RANGED = "player_ranged"  # 플레이어 원거리 기본형
MK_MACHINE_GUN = "machine_gun"  # 기관총형
MK_PUDDLE = "puddle"  # 장판형
MK_BOSS_TRANSPORT = "boss_transport"  # 강화 수송형 보스 (생체 전함)
MK_BOSS_NEST = "boss_nest"  # 독성 둥지 보스
MK_NEST_SPLIT = "nest_split"  # 둥지 분열체 (독성 둥지 2페이즈)
MK_BOSS_IRON = "boss_iron"  # 철갑 파쇄자 보스

# 보스 종류 (정사각형 몸통으로 그림, state.bosses에 정보가 들어감)
BOSS_KINDS = (MK_BOSS_TRANSPORT, MK_BOSS_NEST, MK_NEST_SPLIT, MK_BOSS_IRON)

# 몬스터 상태 비트 (flags & MF_xxx 로 확인)
MF_STUN = 1  # 기절 중
MF_SLOW = 2  # 감속 중
MF_FUSE = 4  # 자폭 준비 중
MF_CHARGE = 8  # 돌진 중 (aim = 돌진 방향)
MF_BURST = 16  # 연사 중 (aim = 조준 방향)
MF_STAGGER = 32  # 보스 경직 중
MF_WARN = 64  # 공격 예고 중 (철갑 파쇄자 돌진 예고 / 산성 분출 예고)
MF_LOCK = 128  # 예고 중 조준 방향 고정
MF_RAGE = 256  # 광폭화 (철갑 파쇄자 장갑판 0장)

# 보스 요격 포탑 상태 (생체 전함 state.bosses[].turrets, 우·좌·하·상 순서)
TURRET_IDLE = 0
TURRET_BURST = 1
TURRET_DISABLED = 2

# state.bosses 한 칸 (dict): {id, kind, max_hp, ...종류별 정보}
#   생체 전함: turrets [우, 좌, 하, 상 상태]
#   철갑 파쇄자: plates (남은 장갑판), plates_max
#   둥지 분열체: name ("알파" / "베타")
# state.lanes 한 줄 (돌진 경로): [id, sx, sy, ex, ey, width, style]
# state.cones 한 줄 (산성 분출 부채꼴): [id, x, y, dir, arc, reach, style]
#   dir = 가운데 방향(도), arc = 전체 각도(도), reach = 몸 중심부터 끝까지 거리(타일)
LANE_CHARGE = "charge"  # 돌진 중 (돌파형)
LANE_WARN = "warn"  # 돌진 예고 - 조준 중
LANE_LOCK = "lock"  # 돌진 예고 - 방향 고정
CONE_WARN = "warn"  # 산성 분출 예고 - 조준 중
CONE_LOCK = "lock"  # 산성 분출 예고 - 방향 고정
CONE_FIRE = "fire"  # 산성 분출 순간

# 포물선 탄 종류 (state.lobs 한 줄: [lid, kind, sx, sy, tx, ty, t])
LOB_BLAST = "blast"  # 포격형
LOB_PUDDLE = "puddle"  # 장판형
LOB_SPORE = "spore"  # 보스 포자탄

# event 메시지 kind
EV_DAMAGE = "damage"  # {target, x, y, amount}
EV_EXPLOSION = "explosion"  # {x, y, r, src}
EV_SNIPER = "sniper"  # {sx, sy, ex, ey, blocked}
EV_MONSTER_DEATH = "monster_death"  # {id, mkind, x, y}  (mkind = 몬스터 종류 MK_xxx)
EV_NOTICE = "notice"  # {x, y, code}

# EV_DAMAGE의 target
DMG_MONSTER = "monster"
DMG_PLAYER = "player"
DMG_BASE = "base"
DMG_STRUCTURE = "structure"
DMG_PART = "part"  # 보스 요격 포탑

# EV_NOTICE의 code (화면 문구는 클라이언트가 정함)
NOTICE_UNSTOPPABLE = "unstoppable"  # 저지 불가
NOTICE_DESTROYED = "destroyed"  # 구조물 즉시 파괴
NOTICE_PART_DISABLED = "part_disabled"  # 보스 포탑 무력화
NOTICE_PLATE_BROKEN = "plate_broken"  # 철갑 파쇄자 장갑판 파괴
NOTICE_RAGE = "rage"  # 철갑 파쇄자 광폭화
NOTICE_CRASH = "crash"  # 철갑 파쇄자 충돌 기절
NOTICE_SPOTTED = "spotted"  # 철갑 파쇄자 플레이어 발견
NOTICE_FUSE = "fuse"  # 둥지 분열체 자폭 준비
NOTICE_BOSS_CLEAR = "boss_clear"  # 보스 클리어 (독성 둥지: 분열체 모두 자폭)

# game_over 메시지의 reason
GO_BASE_DESTROYED = "base_destroyed"
GO_BOSS_REACHED_BASE = "boss_reached_base"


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
