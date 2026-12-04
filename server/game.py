"""게임 규칙 (계산 담당). 네트워크 코드는 넣지 않는다.

- server.py가 lock을 잡은 상태에서 on_*() 와 update()를 부른다.
- 보낼 메시지는 직접 보내지 않고 self.to() / self.broadcast()로 outbox에 넣는다.
- 요청을 거절할 때는 GameError(코드)를 raise 하면 server.py가 error 메시지로 보낸다.
- 위치·체력·데미지·골드 같은 결과는 모두 여기서 정한다 (클라이언트는 그리기만).
"""

from common import protocol as P
from server.battlefield import PLAYER_RADIUS, Battlefield
from server.dummy_data import DUMMY_PLAYER
from server.geom import Vec

# 게임 단계
PHASE_LOBBY = "lobby"  # 캐릭터 선택·준비
PHASE_PREPARE = "prepare"  # 전투 대기 (채집·건축)
PHASE_BATTLE = "battle"  # 전투
PHASE_SHOP = "shop"  # 상점·증강
PHASE_GAME_OVER = "game_over"


class GameError(Exception):
    """요청을 거절할 때 사용. code는 protocol.py의 ERR_* 값."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Player:
    """플레이어 한 명의 데이터."""

    def __init__(self, pid, name):
        self.id = pid
        self.name = name
        self.character = None  # 선택한 캐릭터 이름
        self.ready = False
        self.x = 0.0  # 월드 좌표
        self.y = 0.0
        self.hp = 100  # TODO: 캐릭터별 값으로
        # [몬스터 파트 요청] 아래 칸은 몬스터·battlefield가 쓰므로 지우지 말 것
        #   (약속: server/dummy_data.py의 PlayerForMonsters, 값은 캐릭터별로 바꿔도 됨)
        self.max_hp = DUMMY_PLAYER["max_hp"]  # 최대 체력 (둥지 분열체가 HP 비율로 대상을 고를 때 사용)
        self.defense = DUMMY_PLAYER["def"]  # 방어력 (몬스터 피해 계산용, TODO: 캐릭터별 값으로)
        self.radius = PLAYER_RADIUS  # 몸 반지름(타일, 몬스터 충돌 판정용)
        self.kb_vel = Vec()  # 넉백 속도 (돌파형 / 철갑 파쇄자 돌진에 맞으면 battlefield가 설정)
        self.kb_t = 0.0  # 넉백 남은 시간. 0보다 크면 일반 이동을 막을 것
        self.puddle_cd = 0.0  # 장판 피해 중첩 방지 타이머
        self.gold = 0
        # TODO: 입력 상태, 스킬 쿨다운, 강화, 아이템, 증강 ...

    def lobby_row(self):
        """lobby 메시지에 들어갈 한 줄."""
        return {"id": self.id, "name": self.name,
                "character": self.character, "ready": self.ready}  # fmt: skip

    def state_row(self):
        """state 메시지에 들어갈 한 줄. 크기를 줄이려고 list로 보냄."""
        return [self.id, round(self.x, 2), round(self.y, 2), self.hp]


class Game:
    def __init__(self):
        self.phase = PHASE_LOBBY
        self.players = {}  # pid -> Player
        self.field = Battlefield(self.players)  # 거점·구조물·몬스터·투사체 (server/battlefield.py)
        self.tick = 0
        self.outbox = []  # (대상 pid 또는 None, 메시지) 목록

    # ------------------------------------------------------------
    # 보낼 메시지 쌓기
    # ------------------------------------------------------------
    def to(self, pid, msg):
        self.outbox.append((pid, msg))

    def broadcast(self, msg):
        self.outbox.append((None, msg))

    def take_outbox(self):
        out, self.outbox = self.outbox, []
        return out

    # ------------------------------------------------------------
    # 접속·로비
    # ------------------------------------------------------------
    def on_join(self, pid, msg):
        # TODO: 이름 검사, 버전 검사(P.GAME_VERSION), 인원 검사(P.MAX_PLAYERS),
        #       uid로 재접속 처리, welcome + lobby 보내기
        pass

    def on_leave(self, pid, msg):
        # TODO: 플레이어 제거, 방장 넘기기, lobby 다시 보내기
        pass

    def on_disconnect(self, pid):
        """연결이 끊겼을 때 server.py가 부름."""
        # TODO: 게임 중이면 재접속 대기, 아니면 제거
        self.players.pop(pid, None)

    def on_select_character(self, pid, msg):
        # TODO: 로비 단계인지 확인, 캐릭터 이름 검사, lobby 다시 보내기
        pass

    def on_ready(self, pid, msg):
        # TODO: 준비 표시, 전원 준비면 start_stage()
        pass

    # ------------------------------------------------------------
    # 게임 중 입력
    # ------------------------------------------------------------
    def on_input(self, pid, msg):
        # TODO: 이동 방향·조준·사격 상태를 저장 (실제 이동은 update에서)
        pass

    def on_skill(self, pid, msg):
        # TODO: 쿨다운 확인 후 스킬 효과
        pass

    def on_build(self, pid, msg):
        # TODO: 자원·위치·길 막힘 검사 후 건축
        pass

    def on_interact(self, pid, msg):
        # TODO: 채집·상자·수리
        pass

    # ------------------------------------------------------------
    # 상점·증강
    # ------------------------------------------------------------
    def on_buy(self, pid, msg):
        # TODO: 상점 단계인지, 골드가 충분한지 검사 (부족하면 GameError(P.ERR_NOT_ENOUGH_GOLD))
        pass

    def on_choose_augment(self, pid, msg):
        # TODO: 증강 선택
        pass

    def on_reroll_augment(self, pid, msg):
        # TODO: 리롤권 사용
        pass

    def on_use_item(self, pid, msg):
        # TODO: 아이템 사용 (예: 회복 물약)
        pass

    # ------------------------------------------------------------
    # 단계 진행
    # ------------------------------------------------------------
    def start_stage(self):
        # TODO: 단계 바꾸기, 위치 배치, stage_start 보내기
        pass

    # ------------------------------------------------------------
    # 매 틱 (server.py의 game_loop가 TICK_RATE마다 부름)
    # ------------------------------------------------------------
    def update(self, dt):
        """dt = 한 틱의 시간(초)."""
        self.tick += 1
        if self.phase not in (PHASE_PREPARE, PHASE_BATTLE):
            return

        # TODO: 플레이어 이동(kb_t > 0이면 넉백 중이라 이동 막기), 플레이어 사격
        #       (self.field.add_player_bullet), 스폰(self.field.spawn), 타이머, 클리어 판정
        # 몬스터 이동·공격, 투사체, 장판, 폭발, 피해
        self.field.update(dt)
        for ev in self.field.take_events():
            self.broadcast(ev)

        self.broadcast(self.state_msg())

        if self.field.game_over_reason:
            self.phase = PHASE_GAME_OVER
            self.broadcast({"type": P.GAME_OVER, "reason": self.field.game_over_reason})

    def state_msg(self):
        return {
            "type": P.STATE,
            "tick": self.tick,
            "players": [p.state_row() for p in self.players.values()],
            # monsters, boss, base, structures, bullets, lobs, puddles
            **self.field.state_fields(),
        }
