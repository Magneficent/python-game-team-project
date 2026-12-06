"""게임 규칙 (계산 담당). 네트워크 코드는 넣지 않는다.

- server.py가 lock을 잡은 상태에서 on_*() 와 update()를 부른다.
- 보낼 메시지는 직접 보내지 않고 self.to() / self.broadcast()로 outbox에 넣는다.
- 요청을 거절할 때는 GameError(코드)를 raise 하면 server.py가 error 메시지로 보낸다.
- 위치·체력·데미지·골드 같은 결과는 모두 여기서 정한다 (클라이언트는 그리기만).
- 몬스터·투사체·거점·벽은 server/battlefield.py(Battlefield)가, 몬스터 두뇌는 server/monsters.py가 맡는다.

단계 흐름 (노션 설계서 4장):
    lobby → prepare(첫 라운드 전 준비) → battle(라운드 1) → shop(상점·증강) → battle(라운드 2)
    → … → battle(최종) → extract(헬기 탈출) → game_over → lobby

[4주차 회의 반영]
- 증강: 직업별 5개 + 공통 3개, 1웨이브 전(prepare)에 1번 + 쉬는 시간(shop)마다 1번 = 총 5번.
  레벨 업으로는 증강을 주지 않고, 고른 증강은 다시 나오지 않음. 최대 레벨 3
- 건축 재화는 돌(stone). 돌 지점은 쉬는 시간마다 다시 채워지고, 건축물은 웨이브가 끝나도 남음
- 쓰러지면 그 웨이브가 끝날 때까지 부활 X (부활 증강 제외), 전원이 쓰러지면 즉시 패배
- 누군가 튕기면 게임 종료, 스테이지 이어하기 X (진행 저장 삭제), 전투 도중 참가 X
"""

import math
import random

from common import config as C
from common import protocol as P
from common.augment_roll import draw_card, reroll_card
from server.battlefield import Battlefield
from server.geom import Box, Vec, clamp


class GameError(Exception):
    """요청을 거절할 때 사용. code는 protocol.py의 ERR_* 값."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _num(value, default=0.0):
    """메시지 값을 유한한 실수로 바꾼다. 숫자가 아니거나 inf/NaN이면 default."""
    try:
        v = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return v if math.isfinite(v) else default


# ======================================================================
# 플레이어
# ======================================================================
class Player:
    """플레이어 한 명의 데이터. battlefield·monsters가 쓰는 칸(PlayerForMonsters 약속)도 들어 있다."""

    def __init__(self, pid, name):
        self.id = pid
        self.name = name
        self.character = None  # 선택한 캐릭터 ID (assault / engineer / scout / tank)
        self.ready = False
        self.in_world = False  # 게임 중(맵에 있음)인지. 로비에서는 False
        self.rng = random.Random()  # [4주차] 회피 확률용. Game이 자기 rng로 바꿔 끼움 (시험에서 결과 고정)

        # 위치·몸 (몬스터 파트 약속: id, x, y, hp, max_hp, radius, defense, kb_vel, kb_t, puddle_cd)
        self.x, self.y = C.BASE_CENTER
        self.radius = C.PLAYER_RADIUS
        self.kb_vel = Vec()  # 넉백 속도 (battlefield가 설정, 넉백 중에는 이동 입력 무시)
        self.kb_t = 0.0
        self.puddle_cd = 0.0

        # 입력 (클라이언트는 버튼 상태만 보내고, 실제 이동·발사는 update에서 서버가 계산)
        self.mx = self.my = 0.0
        self.aim = 0.0  # 조준 각도(라디안, 0 = 오른쪽, 아래쪽이 +)
        self.fire = False
        self.last_seq = -1

        self.reset_for_game()

    # ------------------------------------------------------------
    def reset_for_game(self):
        """새 게임을 시작할 때 캐릭터 기본값으로 되돌림 (골드·레벨·강화도 처음부터)."""
        base = C.CHARACTERS.get(self.character or "assault")
        prog = C.data("progression")
        self.base_max_hp = base["hp"]
        self.base_speed = base["speed"]
        self.base_damage = base["damage"]
        self.defense = base["defense"]
        self.can_build = base["can_build"]
        self.skills = list(base["skills"])
        self.weapons = list(base["weapons"])
        self.weapon_idx = 0
        self.fire_cd = 0.0
        self.skill_cd = [0.0, 0.0]
        self.interact_cd = 0.0
        # 강화 (상점·증강)
        self.bonus_hp = 0
        self.speed_mul = 1.0
        self.dmg_mul = 1.0
        self.rate_mul = 1.0
        self.reduction = 0.0  # 받는 피해 감소율
        self.purchases = {}
        # 성장
        self.gold = prog["starting_money"]
        self.xp = 0
        self.level = 1
        self.required_xp = prog["initial_required_xp"]
        self.stone = C.START_STONE  # [4주차] 건축 재화 = 돌 (예전 이름 resources)
        self.build_kinds = list(C.BASIC_BUILDS)  # [4주차] 지을 수 있는 건축물 (건축 확장 증강으로 늘어남)
        self.pending_augments = 0  # 아직 고르지 않은 증강 횟수
        self.augment_offers = []  # 지금 보여 준 후보 카드 목록 ([수정] 등급 없음)
        self.rerolled = [False, False, False]
        self.reroll_tickets = prog["starting_reroll_tickets"]
        # [4주차] 증강 상태
        self.taken = []  # 고른 증강 id (순서대로). 여기 있는 카드는 다시 안 나옴
        self.perks = {}  # 효과 이름 -> params. '켜져 있는' 증강 (if "dodge" in p.perks: ...)
        self.buffs = {}  # 효과 이름 -> 남은 초. 시간 제한 효과 (아킴보, 무적, 은신, 방패 …)
        self.perk_cd = {}  # 효과 이름 -> 남은 초. 자동 발동 증강의 재사용 대기
        self.delay_triple = 0  # 공통 증강 「인내」: 다음 증강 시간에 고를 횟수 (0 = 평소대로 1번)
        self.extra_life = 0  # 공통 증강 「부활」 남은 횟수
        self.charge_t = 0.0  # 정찰가 차지샷: 누르고 있는 시간
        self.guard = 0.0  # 탱커 「수호 방패」로 받은 피해 감소율 (buffs["guard"] 동안)
        # 상태
        self.max_hp = self.base_max_hp
        self.hp = self.max_hp
        self.alive = True
        self.respawn_t = 0.0
        self.shield = 0.0
        self.shield_t = 0.0
        self.boarded = False
        self.kb_t = 0.0
        self.mx = self.my = 0.0
        self.fire = False

    # ------------------------------------------------------------
    @property
    def speed(self):
        return self.base_speed * self.speed_mul

    @property
    def weapon(self):
        return C.weapon(self.weapons[self.weapon_idx])

    def bullet_damage(self):
        dmg = self.weapon["damage"] * self.base_damage * self.dmg_mul
        if self.buffs.get("swap_power", 0) > 0:  # [4주차] 공격가 「교체 사격」: 교체 후 몇 초간 배율
            dmg *= self.perks["swap_power"]["mul"]
        if "hp_power" in self.perks and self.max_hp > 0:  # [4주차] 탱커 「강철 의지」: 남은 체력 비율만큼
            dmg *= 1 + self.perks["hp_power"]["max_bonus"] * self.hp / self.max_hp
        return dmg

    def skill_damage(self, base):
        return base * self.base_damage * self.dmg_mul

    def refresh_max_hp(self):
        """최대 체력이 늘면 늘어난 만큼 현재 체력도 채움."""
        new_max = self.base_max_hp + self.bonus_hp
        if new_max > self.max_hp:
            self.hp += new_max - self.max_hp
        self.max_hp = new_max
        self.hp = min(self.hp, self.max_hp)

    def apply_damage(self, dmg):
        """몬스터 피해를 받음 (battlefield.hit_player가 부름). 실제로 깎인 양을 돌려줌.
        순서: 피해 감소(탱커 방어력은 이미 calc_damage에 들어감) → 방어막 → 체력."""
        if not self.alive or self.boarded or dmg <= 0:
            return 0.0
        if self.buffs.get("invincible", 0) > 0:
            return 0.0  # [4주차] 탱커 「불굴」 무적 시간
        if "dodge" in self.perks and self.rng.random() < self.perks["dodge"]["chance"]:
            return 0.0  # [4주차] 정찰가 「회피」: 확률로 공격 무시
        guard = self.guard if self.buffs.get("guard", 0) > 0 else 0.0  # [4주차] 탱커가 준 방패
        dmg *= 1 - min(0.6, self.reduction + guard)
        if self.shield > 0:
            absorbed = min(self.shield, dmg)
            self.shield -= absorbed
            dmg -= absorbed
        self.hp = max(0.0, self.hp - dmg)
        return dmg

    # ------------------------------------------------------------
    def lobby_row(self):
        """lobby 메시지에 들어갈 한 줄."""
        return {"id": self.id, "name": self.name, "character": self.character, "ready": self.ready}

    def state_row(self):
        """state.players 한 줄 (크기를 줄이려고 list):
        [id, x, y, hp, max_hp, aim, alive, character, shield, respawn, name, weapon]"""
        return [self.id, round(self.x, 2), round(self.y, 2), round(self.hp), round(self.max_hp),
                round(self.aim, 3), 1 if self.alive else 0, self.character, round(self.shield),
                round(self.respawn_t, 1), self.name, self.weapons[self.weapon_idx]]


# ======================================================================
# 게임
# ======================================================================
class Game:
    def __init__(self, seed=None):
        # [4주차] 진행 저장(progress_path, max_cleared)을 지움: 회의 결정 "스테이지 이어하기 X"
        self.phase = P.PHASE_LOBBY
        self.players = {}  # pid -> Player
        self.tick = 0
        self.outbox = []  # (대상 pid 또는 None, 메시지) 목록
        self.rng = random.Random(seed)
        self._new_field()
        self.round = 1
        self.timer = 0.0  # 현재 단계 남은 시간
        self.elapsed = 0.0  # 라운드 시작 후 흐른 시간
        self.schedule = []  # 라운드 등장 예정 [(시각, 몬스터 종류)]
        self.heli_stage = "idle"  # idle / landing / landed / departing
        self.heli_t = 0.0
        self.end_t = 0.0

    def _new_field(self):
        self.field = Battlefield(self.players)
        self.field.on_kill = self.on_monster_killed
        # [4주차] 증강 효과를 battlefield 사건에 연결 (맞았을 때 / 탄이 맞혔을 때 / 건축물이 부서졌을 때)
        self.field.on_player_hurt = self.on_player_hurt
        self.field.on_bullet_hit = self.on_player_bullet_hit
        self.field.on_structure_lost = self.on_structure_lost
        self.stone_nodes = {cell: C.STONE_AMOUNT for cell in C.STONE_NODES}  # [4주차] 맵의 돌 지점

    def unlocked_rounds(self):
        """[4주차] 이어하기가 없으므로 항상 1라운드만 열림 (클라이언트 라운드 선택 화면 호환용)"""
        return [1]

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

    def event(self, kind, pid=None, **data):
        """event 메시지. pid가 있으면 그 사람에게만, 없으면 모두에게."""
        msg = {"type": P.EVENT, "kind": kind, **data}
        if pid is None:
            self.broadcast(msg)
        else:
            self.to(pid, msg)

    def message(self, text):
        """모두의 화면 위쪽에 안내 문구."""
        self.event(P.EV_MESSAGE, text=text)

    def lobby_msg(self):
        return {"type": P.LOBBY, "phase": self.phase, "max_players": C.MAX_PLAYERS,
                "players": [p.lobby_row() for p in self.players.values()],
                "unlocked_rounds": self.unlocked_rounds()}

    def _player(self, pid):
        p = self.players.get(pid)
        if p is None:
            raise GameError(P.ERR_WRONG_PHASE)  # join 전에 보낸 요청
        return p

    def _in_game(self):
        return self.phase in (P.PHASE_PREPARE, P.PHASE_BATTLE, P.PHASE_SHOP, P.PHASE_EXTRACT)

    # ------------------------------------------------------------
    # 접속·로비
    # ------------------------------------------------------------
    def on_join(self, pid, msg):
        if pid in self.players:
            return
        if msg.get("version") != P.GAME_VERSION:
            raise GameError(P.ERR_VERSION)
        if len(self.players) >= C.MAX_PLAYERS:
            raise GameError(P.ERR_ROOM_FULL)
        if self.phase != P.PHASE_LOBBY:
            raise GameError(P.ERR_WRONG_PHASE)  # 게임 중에는 들어올 수 없음 (재접속은 범위 밖)
        name = str(msg.get("name") or "").strip()[:12] or f"플레이어{pid}"
        self.players[pid] = Player(pid, name)
        self.players[pid].rng = self.rng  # [4주차] 회피 확률도 게임 난수를 씀 (seed 고정 시험용)
        self.to(pid, {"type": P.WELCOME, "id": pid, "version": P.GAME_VERSION,
                      "unlocked_rounds": self.unlocked_rounds()})
        self.broadcast(self.lobby_msg())

    def on_leave(self, pid, msg):
        self.on_disconnect(pid)

    def on_disconnect(self, pid):
        """연결이 끊겼을 때 server.py가 부름. 재접속 대기 없이 바로 뺀다."""
        p = self.players.pop(pid, None)
        if p is None:
            return
        if not self.players and self.phase != P.PHASE_LOBBY:
            self.reset_to_lobby()  # 모두 나가면 처음으로
            return
        if self._in_game():
            # [4주차] 회의 결정: 누군가 튕기면 게임 종료 (결과 화면 뒤 로비로)
            self.message(f"{p.name} 님의 연결이 끊겨 게임을 끝냅니다")
            self.game_over(False, P.GO_DISCONNECTED)
            return
        self.broadcast(self.lobby_msg())
        self._check_all_ready()

    def on_select_character(self, pid, msg):
        p = self._player(pid)
        if self.phase != P.PHASE_LOBBY:
            raise GameError(P.ERR_WRONG_PHASE)
        character = msg.get("character")
        if character not in C.CHARACTERS:
            raise GameError(P.ERR_BAD_MESSAGE)
        p.character = character
        self.broadcast(self.lobby_msg())

    def on_ready(self, pid, msg):
        p = self._player(pid)
        if self.phase == P.PHASE_LOBBY:
            if p.character is None:
                raise GameError(P.ERR_WRONG_PHASE)
            p.ready = bool(msg.get("ready", True))
            # [4주차] 이어하기 X: 클라이언트가 보낸 round는 무시하고 항상 1라운드부터
            self.broadcast(self.lobby_msg())
            self._check_all_ready()
        elif self.phase == P.PHASE_SHOP:
            p.ready = bool(msg.get("ready", True))  # 상점 시간을 건너뛰고 싶다는 표시
            self._check_all_ready()
        else:
            raise GameError(P.ERR_WRONG_PHASE)

    def _check_all_ready(self):
        if not self.players or not all(p.ready for p in self.players.values()):
            return
        if self.phase == P.PHASE_LOBBY:
            self.start_game(1)  # [4주차] 항상 1웨이브부터
        elif self.phase == P.PHASE_SHOP:
            self.start_round(self.round + 1)

    # ------------------------------------------------------------
    # 게임 중 입력
    # ------------------------------------------------------------
    def on_input(self, pid, msg):
        """이동 방향·조준·사격 '상태'만 저장한다. 실제 이동·발사는 update에서."""
        p = self._player(pid)
        seq = msg.get("seq")
        if isinstance(seq, int) and not isinstance(seq, bool):
            if seq <= p.last_seq:
                return  # 늦게 도착한 옛 입력
            p.last_seq = seq
        # 범위를 잘라서 조작한 값(속도 99 등)을 막음
        p.mx = clamp(_num(msg.get("move_x")), -1.0, 1.0)
        p.my = clamp(_num(msg.get("move_y")), -1.0, 1.0)
        p.aim = _num(msg.get("aim"), p.aim)
        p.fire = bool(msg.get("fire"))

    def on_skill(self, pid, msg):
        p = self._player(pid)
        if not self._in_game():
            raise GameError(P.ERR_WRONG_PHASE)
        if not p.alive or p.boarded:
            raise GameError(P.ERR_DEAD)
        slot = msg.get("slot")
        if slot not in (0, 1) or isinstance(slot, bool):
            raise GameError(P.ERR_BAD_MESSAGE)
        if p.skill_cd[slot] > 0:
            raise GameError(P.ERR_COOLDOWN)
        skill = p.skills[slot]
        if getattr(self, f"_skill_{skill}")(p, C.SKILLS[skill]) is False:
            return  # 효과가 없었으면 쿨타임도 돌지 않음
        p.skill_cd[slot] = C.SKILLS[skill]["cooldown"]
        self.event(P.EV_SKILL, player=p.id, skill=skill,
                   x=round(p.x, 2), y=round(p.y, 2), r=C.SKILLS[skill].get("range", 0))

    def on_build(self, pid, msg):
        """건축물 1칸 짓기: 직업·종류·돌·거리·자리를 검사한 뒤 battlefield에 추가.
        [4주차] kind로 벽 / 울타리 / 포탑 / 지뢰를 고름 (벽 말고는 건축 확장 증강이 있어야 함)"""
        p = self._player(pid)
        if not self._in_game():
            raise GameError(P.ERR_WRONG_PHASE)
        if not p.alive or p.boarded:
            raise GameError(P.ERR_DEAD)
        if not p.can_build:
            raise GameError(P.ERR_CANNOT_BUILD)
        kind = msg.get("kind", "wall")
        if kind not in C.BUILDS:
            raise GameError(P.ERR_BAD_MESSAGE)
        if kind not in p.build_kinds:
            raise GameError(P.ERR_CANNOT_BUILD)  # [4주차] 아직 열리지 않은 건축물
        cell = (math.floor(_num(msg.get("x"), -1)), math.floor(_num(msg.get("y"), -1)))
        if not (1 <= cell[0] <= C.MAP_W - 2 and 1 <= cell[1] <= C.MAP_H - 2):
            raise GameError(P.ERR_BLOCKED)  # 맵 가장자리는 몬스터가 나오는 곳이라 막음
        center = Vec(cell[0] + 0.5, cell[1] + 0.5)
        if center.distance_to((p.x, p.y)) > C.BUILD_RANGE:
            raise GameError(P.ERR_TOO_FAR)
        cost = C.build_cost(kind, p.character)  # [4주차] 종류별 돌 비용 (건축가는 절반)
        if p.stone < cost:
            raise GameError(P.ERR_NOT_ENOUGH_RESOURCE)
        if kind == "mine":  # [4주차] 지뢰는 칸을 막지 않으므로 칸 중앙에 지뢰만 놓음
            self._place_mine(p, center, C.SKILLS["mine"])
            p.stone -= cost
            return
        box = Box(cell[0], cell[1], 1, 1)
        blocked = (
            cell in self.field.structures
            or self.stone_nodes.get(cell, 0) > 0
            or box.overlaps(self.field.base)
            or any(o.in_world and box.circle_hits(Vec(o.x, o.y), o.radius) for o in self.players.values())
            or any(box.circle_hits(m.pos, m.radius) for m in self.field.monsters)
        )
        if blocked or self.field.add_structure(cell, owner=p.id, kind=kind) is None:
            raise GameError(P.ERR_BLOCKED)
        p.stone -= cost

    def on_interact(self, pid, msg):
        """F키: 헬기 탑승 또는 가까운 자원 채집."""
        p = self._player(pid)
        if not self._in_game():
            raise GameError(P.ERR_WRONG_PHASE)
        if not p.alive or p.boarded:
            raise GameError(P.ERR_DEAD)
        if p.interact_cd > 0:
            return  # 너무 빨리 누름 (응답 없이 무시)
        p.interact_cd = C.INTERACT_COOLDOWN
        if self.phase == P.PHASE_EXTRACT:
            if self.heli_stage != "landed":
                raise GameError(P.ERR_WRONG_PHASE)
            if Vec(C.BASE_CENTER).distance_to((p.x, p.y)) > C.BOARD_RANGE:
                raise GameError(P.ERR_TOO_FAR)
            p.boarded = True
            p.fire = False
            self.message(f"{p.name} 님이 헬기에 탔습니다")
            self._check_all_boarded()
            return
        best, best_d = None, C.GATHER_RANGE
        for cell, amount in self.stone_nodes.items():
            if amount <= 0:
                continue
            d = Vec(cell[0] + 0.5, cell[1] + 0.5).distance_to((p.x, p.y))
            if d <= best_d:
                best, best_d = cell, d
        if best is None:
            raise GameError(P.ERR_NOTHING)
        got = min(C.GATHER_AMOUNT, self.stone_nodes[best])
        self.stone_nodes[best] -= got  # [4주차] 다 캐도 쉬는 시간에 refill_stone()이 다시 채움
        p.stone += got

    def refill_stone(self):
        """[4주차] 쉬는 시간이 시작될 때 돌 지점을 처음 양으로 다시 채움 (회의 결정: 돌은 재생성).
        다 캔 자리에 건축물을 지었으면 건너뜀 (돌과 건축물이 겹치지 않게)"""
        for cell in C.STONE_NODES:
            if cell not in self.field.structures:
                self.stone_nodes[cell] = C.STONE_AMOUNT

    def _check_all_boarded(self):
        """살아 있는 사람이 모두 탔으면 이륙."""
        alive = [o for o in self.players.values() if o.alive]
        if self.heli_stage == "landed" and alive and all(o.boarded for o in alive):
            self.heli_stage, self.heli_t = "departing", 0.0

    # ------------------------------------------------------------
    # 스킬 (slot 0 = Q, slot 1 = E). False를 돌려주면 쿨타임이 돌지 않음
    # ------------------------------------------------------------
    def _aim_vec(self, p):
        return Vec(math.cos(p.aim), math.sin(p.aim))

    def _skill_grenade(self, p, cfg):
        """공격가 Q: 조준 방향 최대 사거리로 수류탄 (몬스터에게만 범위 피해)"""
        target = Vec(p.x, p.y) + self._aim_vec(p) * cfg["range"]
        self.field.clamp_to_map(target, 0.5)
        self.field.add_grenade((p.x, p.y), target, p.skill_damage(cfg["damage"]), cfg["radius"])

    def _skill_swap(self, p, cfg):
        """공격가 E: 무기 2개를 번갈아 사용 (노션: 공격가 기본 스킬 '무기 두 개')"""
        if len(p.weapons) < 2:
            return False
        p.weapon_idx = (p.weapon_idx + 1) % len(p.weapons)
        p.fire_cd = max(p.fire_cd, 0.2)
        if "swap_power" in p.perks:  # [4주차] 공격가 「교체 사격」: 교체 후 몇 초간 피해 배율
            p.buffs["swap_power"] = p.perks["swap_power"]["duration"]

    def _skill_mine(self, p, cfg):
        """건축가 Q: 발밑에 지뢰 (최대 개수를 넘으면 가장 오래된 것 제거)"""
        self._place_mine(p, (p.x, p.y), cfg)

    def _place_mine(self, p, pos, cfg):
        """[4주차] 지뢰 놓기 (스킬과 건축 확장 증강이 같이 씀). 최대 개수를 넘으면 가장 오래된 것 제거"""
        mine_list = [m for m in self.field.mines if m.owner == p.id]
        if len(mine_list) >= cfg["max"]:
            self.field.mines.remove(mine_list[0])
        self.field.add_mine(pos, p.id, p.skill_damage(cfg["damage"]))

    def _skill_repair(self, p, cfg):
        """건축가 E: 거점 수리 + 주변 벽 완전 수리 (노션: 건축물 수리)"""
        f = self.field
        f.base_hp = min(f.base_max_hp, f.base_hp + C.REPAIR_BASE)
        for s in f.structures.values():
            if s.box.center.distance_to((p.x, p.y)) <= C.REPAIR_RANGE:
                s.hp = s.max_hp  # [4주차] 건축물 종류마다 최대 체력이 다름

    def _skill_dash(self, p, cfg):
        """정찰가 Q: 이동 방향(없으면 조준 방향)으로 순간 이동. 벽·거점에서 멈춤"""
        d = Vec(p.mx, p.my)
        d = d.normalize() if d.length_squared() > 0 else self._aim_vec(p)
        for _ in range(int(cfg["distance"] / 0.2)):
            self._move(p, d.x * 0.2, d.y * 0.2)
        p.kb_t = 0.0

    def _skill_snipe(self, p, cfg):
        """정찰가 E: 일직선 관통 저격. 선분과 몬스터 원의 거리로 판정해 맞은 적 모두에게 피해"""
        start = Vec(p.x, p.y)
        d = self._aim_vec(p)
        end = start + d * cfg["range"]
        for m in list(self.field.monsters):
            if m.remove:
                continue
            rel = m.pos - start
            t = clamp(rel.x * d.x + rel.y * d.y, 0.0, cfg["range"])  # 선분 위 가장 가까운 점
            closest = start + d * t
            if closest.distance_to(m.pos) <= m.radius + cfg["width"]:
                far = max(0.0, t - C.SCOUT_FAR_START) * C.SCOUT_FAR_BONUS
                m.take_damage(p.skill_damage(cfg["damage"]) * (1 + far), start)
        self.event(P.EV_BEAM, sx=round(start.x, 2), sy=round(start.y, 2),
                   ex=round(end.x, 2), ey=round(end.y, 2))

    def _skill_shield(self, p, cfg):
        """탱커 Q: 주변 팀원(자신 포함)에게 방어막 (노션: 방어막 팀원 부여)"""
        for o in self.players.values():
            if o.alive and o.in_world and Vec(o.x, o.y).distance_to((p.x, p.y)) <= cfg["range"]:
                o.shield = max(o.shield, cfg["amount"])
                o.shield_t = cfg["duration"]

    def _skill_taunt(self, p, cfg):
        """탱커 E: 주변 몬스터가 잠시 탱커만 노림 (면역 몬스터는 '저지 불가' 표시)"""
        everywhere = "taunt_all" in p.perks
        for m in self.field.monsters:
            if m.remove:
                continue
            if everywhere:
                # [4주차] 탱커 「전장 도발」: 맵 전체, 단 거점 공격형 몬스터와 보스는 제외 (회의 결정)
                if m.TARGET == "player" and m.KIND not in P.BOSS_KINDS:
                    m.apply_taunt(p, cfg["duration"])
            elif m.pos.distance_to((p.x, p.y)) <= cfg["range"]:
                m.apply_taunt(p, cfg["duration"])

    # ------------------------------------------------------------
    # 상점·증강
    # ------------------------------------------------------------
    def shop_item(self, key):
        for item in C.data("shop")["items"]:
            if item["key"] == key:
                return item
        w = C.weapon(key)
        if w is not None and "price" in w:
            return {"key": key, "name": w["name"], "price": w["price"], "effect": "weapon"}
        return None

    def on_buy(self, pid, msg):
        p = self._player(pid)
        if self.phase != P.PHASE_SHOP:
            raise GameError(P.ERR_WRONG_PHASE)
        item = self.shop_item(msg.get("item"))
        if item is None:
            raise GameError(P.ERR_BAD_MESSAGE)
        key, effect = item["key"], item["effect"]
        if effect in UPGRADE_EFFECTS and p.purchases.get(key, 0) >= C.UPGRADE_LIMIT:
            raise GameError(P.ERR_LIMIT)
        if effect == "weapon" and key in p.weapons:
            raise GameError(P.ERR_ALREADY_OWNED)
        if p.gold < item["price"]:
            raise GameError(P.ERR_NOT_ENOUGH_GOLD)
        p.gold -= item["price"]
        p.purchases[key] = p.purchases.get(key, 0) + 1
        if effect == "weapon":
            p.weapons[p.weapon_idx] = key  # 지금 들고 있는 무기 칸을 바꿈
        elif effect == "experience":
            self.give_xp(p, item["amount"])
        else:
            self.apply_effect(p, effect, item["amount"])
        self.event(P.EV_PURCHASE, pid=pid, item=key, name=item["name"])

    def apply_effect(self, p, effect, amount):
        """상점 상품·증강 카드가 같이 쓰는 효과 적용."""
        if effect == "heal":
            p.hp = min(p.max_hp, p.hp + amount)
        elif effect == "max_health":
            p.bonus_hp += amount
            p.refresh_max_hp()
        elif effect == "speed":
            p.speed_mul += amount
        elif effect == "damage_reduction":
            p.reduction += amount
        elif effect == "attack_damage_multiplier":
            p.dmg_mul += amount
        elif effect == "attack_speed_multiplier":
            p.rate_mul += amount

    def augment_pool(self, p):
        """[4주차] 이 플레이어가 받을 수 있는 증강: 내 직업 카드 + 공통 카드, 이미 고른 카드는 뺌"""
        return [c for c in C.data("augments")["choices"]
                if c["class"] in (p.character, "common") and c["id"] not in p.taken]

    def grant_augment(self, p):
        """[4주차] 증강 시간(1웨이브 전 준비 시간 / 웨이브 사이 쉬는 시간)마다 1번.
        공통 증강 「인내」를 골랐으면 이번에 3번 (레벨 업으로는 주지 않음)"""
        p.pending_augments += p.delay_triple or 1  # 0이면 평소대로 1번
        p.delay_triple = 0
        self.send_augment_offer(p)

    def send_augment_offer(self, p):
        """고를 증강이 남아 있으면 카드를 최대 3장 뽑아 보냄 (분류가 겹치지 않게)."""
        if p.augment_offers:  # 전에 보여 준 카드를 아직 안 골랐으면 같은 카드를 다시 보냄
            self._send_offer(p)
            return
        if p.pending_augments <= 0:
            return
        catalog = C.data("augments")
        pool = self.augment_pool(p)  # [4주차] 내 직업 + 공통, 고른 것 제외
        offers = []
        for _ in range(3):
            used = {card["category"] for card in offers}  # [수정] offers = 카드 목록
            used_ids = {card["id"] for card in offers}
            candidates = [c for c in pool if c["category"] not in used and c["id"] not in used_ids]
            if not candidates:  # 분류가 모자라면 겹쳐도 됨
                candidates = [c for c in pool if c["id"] not in used_ids]
            # [4주차] 고른 카드가 빠지면서 후보가 바닥날 수 있음. 예전처럼 while로 다시 뽑으면
            # 후보가 없을 때 끝나지 않으므로, draw_card가 None이면 (후보 없음) 그만 뽑음
            card = draw_card(catalog, candidates)
            if card is None:
                break
            offers.append(card)
        if not offers:  # 받을 수 있는 카드가 하나도 안 남음 → 이번 증강은 없음
            p.pending_augments = 0
            return
        p.augment_offers = offers
        p.rerolled = [False] * len(offers)
        self._send_offer(p)

    def _send_offer(self, p):
        self.to(p.id, {"type": P.AUGMENT_OFFER,
                       "cards": [{"id": card["id"]} for card in p.augment_offers],  # [수정] 등급 없이 카드 id만
                       "reroll_tickets": p.reroll_tickets,
                       "reroll_allowed": [not r for r in p.rerolled]})

    def on_choose_augment(self, pid, msg):
        p = self._player(pid)
        index = msg.get("index")
        if not p.augment_offers:
            raise GameError(P.ERR_WRONG_PHASE)
        if type(index) is not int or not 0 <= index < len(p.augment_offers):
            raise GameError(P.ERR_BAD_MESSAGE)
        card = p.augment_offers[index]  # [수정] 등급 없이 카드만
        # [4주차] 카드의 효과를 켜고(params 수치 그대로), 고른 카드는 다시 안 나오게 기억
        self.apply_augment(p, card)
        p.taken.append(card["id"])
        p.augment_offers = []
        p.pending_augments -= 1
        self.event(P.EV_AUGMENT_CHOSEN, pid=pid, index=index, id=card["id"])
        if self.phase in (P.PHASE_PREPARE, P.PHASE_SHOP):
            self.send_augment_offer(p)  # [4주차] 「인내」로 더 쌓여 있으면 다음 카드 (준비 시간에도)

    def apply_augment(self, p, card):
        """[4주차] 증강 카드 적용. effect_type 이름으로 효과를 켬 (getattr 연결표, 11-1 스킬과 같은 방식).
        대부분은 p.perks에 등록만 하고, 실제 효과는 그 효과를 쓰는 곳(사격·피해·매 틱)에서 확인"""
        effect = card["effect_type"]
        if effect not in AUGMENT_EFFECTS:
            raise GameError(P.ERR_BAD_MESSAGE)  # augments.json에 오타가 있으면 바로 드러남
        params = dict(card.get("params", {}))
        p.perks[effect] = params
        handler = getattr(self, f"_aug_{effect}", None)  # 고르는 순간 바로 바뀌는 것만 함수가 있음
        if handler is not None:
            handler(p, params)

    def _aug_more_builds(self, p, params):
        p.build_kinds = list(C.BUILD_KINDS)  # 건축가 「건축 확장」: 포탑·울타리·지뢰 열기

    def _aug_delay_triple(self, p, params):
        p.delay_triple = params.get("count", 3)  # 공통 「인내」: 다음 증강 시간에 3번

    def _aug_extra_life(self, p, params):
        p.extra_life += params.get("count", 1)  # 공통 「부활」

    def _aug_akimbo(self, p, params):
        p.perk_cd["akimbo"] = 0.0  # 고르자마자 첫 아킴보가 켜지게

    def on_reroll_augment(self, pid, msg):
        p = self._player(pid)
        index = msg.get("index")
        if not p.augment_offers or p.reroll_tickets <= 0:
            raise GameError(P.ERR_WRONG_PHASE)
        if type(index) is not int or not 0 <= index < len(p.augment_offers) or p.rerolled[index]:
            raise GameError(P.ERR_BAD_MESSAGE)
        # [4주차] 다시 뽑을 때도 내 직업 + 공통, 고른 것 제외에서만
        replacement = reroll_card(C.data("augments"), p.augment_offers, index, self.augment_pool(p))
        if replacement is None:
            raise GameError(P.ERR_WRONG_PHASE)
        p.augment_offers[index] = replacement
        p.rerolled[index] = True
        p.reroll_tickets -= 1
        self._send_offer(p)

    def on_use_item(self, pid, msg):
        raise GameError(P.ERR_WRONG_PHASE)  # 아이템 칸은 이번 범위에서 쓰지 않음

    # ------------------------------------------------------------
    # 보상
    # ------------------------------------------------------------
    def on_monster_killed(self, m):
        """battlefield가 몬스터가 죽을 때 부름. 골드·경험치는 전원에게 같은 양 (노션 2주차)."""
        key = "boss" if m.KIND in P.BOSS_KINDS else m.KIND
        gold = C.KILL_GOLD.get(key, C.KILL_GOLD["default"])
        xp = C.KILL_XP.get(key, C.KILL_XP["default"])
        for p in self.players.values():
            if p.in_world:
                rush = p.perks.get("gold_rush")  # [4주차] 공통 「골드 러시」: 골드 배율, 경험치 X
                p.gold += gold * rush["mul"] if rush else gold
                self.give_xp(p, xp)

    def give_xp(self, p, amount):
        """[4주차] 최대 레벨 3에서 멈춤. 레벨 업으로는 증강을 주지 않음 (증강은 웨이브 일정으로만)"""
        if p.level >= C.MAX_LEVEL or "gold_rush" in p.perks:
            return
        prog = C.data("progression")
        p.xp += int(amount)
        while p.level < C.MAX_LEVEL and p.xp >= p.required_xp:
            p.xp -= p.required_xp
            p.level += 1
            p.required_xp += prog["required_xp_per_level"]
            self.event(P.EV_LEVEL_UP, pid=p.id, level=p.level)
        if p.level >= C.MAX_LEVEL:
            p.xp = 0  # 만렙이면 경험치 바를 비워 둠

    # ------------------------------------------------------------
    # [4주차] 증강 효과: battlefield 사건에 연결된 함수 (맞았을 때 / 맞혔을 때 / 부서졌을 때)
    # ------------------------------------------------------------
    def on_player_hurt(self, p, dmg):
        """플레이어가 피해를 받은 뒤 (battlefield.hit_player가 부름)."""
        thorns = p.perks.get("thorns")
        if thorns:  # 탱커 「가시 갑옷」: 받은 피해 일부를 가장 가까운 적에게 (가까이 있는 적 = 때린 적일 가능성이 큼)
            near = [m for m in self.field.monsters
                    if not m.remove and m.pos.distance_to((p.x, p.y)) <= thorns["range"] + m.radius]
            if near:
                target = min(near, key=lambda m: m.pos.distance_to((p.x, p.y)))
                target.lose_hp(dmg * thorns["ratio"])  # 방어력 무시 (돌려주는 피해)
        if p.max_hp <= 0 or p.hp <= 0:
            return
        ratio = p.hp / p.max_hp
        for name in ("invincible", "stealth"):  # 탱커 「불굴」·정찰가 「은신」: 체력이 낮아지면 자동 발동
            cfg = p.perks.get(name)
            if cfg and ratio <= cfg["threshold"] and p.perk_cd.get(name, 0) <= 0:
                p.buffs[name] = cfg["duration"]
                p.perk_cd[name] = cfg["cooldown"]
                self.event(P.EV_SKILL, player=p.id, skill=name, x=round(p.x, 2), y=round(p.y, 2), r=0)

    def on_player_bullet_hit(self, b, m, atk):
        """플레이어 탄이 몬스터를 맞힌 뒤 (battlefield._player_bullet_hit가 부름). atk = 실제로 맞힌 피해"""
        p = b.owner
        perks = p.perks
        if "slow_rounds" in perks:  # 공격가 「둔화탄」
            m.apply_slow(perks["slow_rounds"]["mul"], perks["slow_rounds"]["duration"])
        if "knockback" in perks:  # 정찰가 「넉백탄」: 탄이 날아가던 방향으로 밀기
            m.apply_knockback(b.vel, perks["knockback"]["distance"])
        if "mark" in perks:  # 정찰가 「집중 공격」: 표시한 적은 아군에게 배율만큼 피해
            self.field.marks[m.id] = [p.id, perks["mark"]["duration"], perks["mark"]["mul"]]
        if "lifesteal" in perks and p.alive:  # 공격가 「흡혈」
            p.hp = min(p.max_hp, p.hp + atk * perks["lifesteal"]["ratio"])
        if "grenade_rounds" in perks:  # 공격가 「유탄」: 맞은 자리에 작은 폭발 (몬스터만 피해)
            cfg = perks["grenade_rounds"]
            self.field.blast_monsters(b.pos, cfg["radius"], atk * cfg["ratio"], "grenade")

    def on_structure_lost(self, s):
        """건축물이 부서진 뒤 (battlefield가 부름). 건축가 「자폭 장치」: 그 자리에서 폭발"""
        owner = self.players.get(s.owner)
        cfg = owner.perks.get("detonate") if owner else None
        if cfg:
            self.field.blast_monsters(s.box.center, cfg["radius"], owner.skill_damage(cfg["damage"]), "mine")

    def _update_augments(self, p, dt):
        """매 틱: 시간 제한 효과를 줄이고, 시간마다 자동으로 발동하는 증강을 처리."""
        # 남은 시간을 dt만큼 줄이고 끝난 것은 지움 (8-1 쿨타임 패턴을 dict 하나로)
        p.buffs = {k: t - dt for k, t in p.buffs.items() if t - dt > 0}
        p.perk_cd = {k: t - dt for k, t in p.perk_cd.items() if t - dt > 0}
        if not p.alive or self.phase not in (P.PHASE_BATTLE, P.PHASE_EXTRACT):
            return  # 자동 발동은 전투 중에만
        perks, f = p.perks, self.field
        cfg = perks.get("akimbo")  # 공격가 「아킴보」: cooldown마다 duration초 동안 2연발
        if cfg and "akimbo" not in p.perk_cd:
            p.buffs["akimbo"] = cfg["duration"]
            p.perk_cd["akimbo"] = cfg["cooldown"]
            self.event(P.EV_SKILL, player=p.id, skill="akimbo", x=round(p.x, 2), y=round(p.y, 2), r=0)
        cfg = perks.get("guard_ally")  # 탱커 「수호 방패」: 근처에서 체력 비율이 가장 낮은 팀원에게
        if cfg and "guard_ally" not in p.perk_cd:
            team = [o for o in self.players.values() if o.alive and o.in_world
                    and Vec(o.x, o.y).distance_to((p.x, p.y)) <= cfg["range"]]
            if team:
                target = min(team, key=lambda o: o.hp / max(o.max_hp, 1))
                target.buffs["guard"] = cfg["duration"]
                target.guard = cfg["reduction"]
                p.perk_cd["guard_ally"] = cfg["interval"]
                self.event(P.EV_SKILL, player=target.id, skill="shield",
                           x=round(target.x, 2), y=round(target.y, 2), r=0)
        cfg = perks.get("repair_drone")  # 건축가 「수리 드론」: 반경 안 다친 건축물을 천천히 고침
        if cfg:
            for s in f.structures.values():
                if s.hp < s.max_hp and s.box.center.distance_to((p.x, p.y)) <= cfg["range"]:
                    s.hp = min(s.max_hp, s.hp + cfg["rate"] * dt)
        cfg = perks.get("base_blast")  # 건축가 「거점 방출」: 적이 몰리면 거점 체력을 써서 주변 폭발
        if cfg and "base_blast" not in p.perk_cd and f.base_hp > cfg["cost"] * 2:
            center = f.base.center
            near = sum(1 for m in f.monsters if not m.remove and m.pos.distance_to(center) <= cfg["radius"])
            if near >= cfg["min_monsters"]:
                f.base_hp -= cfg["cost"]
                f.blast_monsters(center, cfg["radius"], p.skill_damage(cfg["damage"]), "artillery")
                p.perk_cd["base_blast"] = cfg["interval"]
        cfg = perks.get("base_guard")  # 건축가 「거점 보호막」: 거점 체력이 낮으면 잠시 무적
        if cfg and "base_guard" not in p.perk_cd and f.base_hp <= f.base_max_hp * cfg["threshold"]:
            f.base_invuln_t = cfg["duration"]
            p.perk_cd["base_guard"] = cfg["cooldown"]
            self.message(f"{p.name}: 거점 보호막 {cfg['duration']}초!")

    # ------------------------------------------------------------
    # 단계 진행
    # ------------------------------------------------------------
    def _spawn_point(self, i, n):
        """i번째 플레이어의 시작 위치: 거점 둘레에 고르게."""
        a = 2 * math.pi * i / max(1, n) + math.pi / 4
        cx, cy = C.BASE_CENTER
        return cx + math.cos(a) * 2.2, cy + math.sin(a) * 2.2

    def start_game(self, start_round):
        """로비에서 전원 준비 → 새 판 시작 (준비 시간부터)."""
        self.round = max(1, min(C.ROUND_COUNT, start_round))
        self._new_field()
        self.field.round = self.round
        self.schedule = []
        self.heli_stage, self.heli_t = "idle", 0.0
        n = len(self.players)
        for i, p in enumerate(self.players.values()):
            p.reset_for_game()
            p.in_world = True
            p.ready = False
            p.x, p.y = self._spawn_point(i, n)
        self.phase = P.PHASE_PREPARE
        self.timer = C.PREPARE_TIME
        self.broadcast({"type": P.STAGE_START, "round": self.round, "rounds_total": C.ROUND_COUNT,
                        "phase": self.phase, "time_left": self.timer})
        self.message(f"웨이브 {self.round} 준비 - 증강을 고르고, 돌을 캐고(F) 건축하세요(우클릭)")
        for p in self.players.values():
            self.grant_augment(p)  # [4주차] 1웨이브 시작 전에 증강 1번 (STAGE_START 뒤에 보내야 클라가 창을 엶)
        print(f"[game] 게임 시작 (라운드 {self.round}, {n}명)")

    def start_round(self, number):
        """라운드 시작: 등장 일정을 만들고 전투 단계로."""
        self.round = number
        self.field.round = number
        cfg = C.ROUNDS[number - 1]
        self.phase = P.PHASE_BATTLE
        self.elapsed = 0.0
        self.timer = cfg["duration"]
        schedule = []
        party = C.SPAWN_PARTY.get(len(self.players), 1.0)  # 인원수에 맞춰 몬스터 수 조절
        for kind, count in cfg["spawns"]:
            count = max(1, round(count * party))
            for k in range(count):
                # 시간 안에 고르게 + 약간 흔들어서 한꺼번에 몰려나오지 않게
                t = (k + 0.5) * cfg["duration"] / count + self.rng.uniform(-1.5, 1.5)
                schedule.append((max(0.5, min(cfg["duration"] - 0.5, t)), kind))
        if cfg["boss"]:
            schedule.append((cfg["boss"][1], cfg["boss"][0]))
        self.schedule = sorted(schedule)
        for p in self.players.values():
            p.ready = False
        self.broadcast({"type": P.STAGE_START, "round": number, "rounds_total": C.ROUND_COUNT,
                        "phase": self.phase, "time_left": self.timer})
        self.message(f"라운드 {number} 시작!" + (" 보스가 다가옵니다" if cfg["boss"] else ""))

    def _edge_point(self, kind):
        """맵 가장자리 아무 곳 (보스는 몸 크기만큼 안쪽)."""
        half = {"boss_transport": 1.6, "boss_nest": 1.6, "boss_iron": 1.1}.get(kind, 0.5)
        side = self.rng.randrange(4)
        if side in (0, 1):
            x = half + 0.5 if side == 0 else C.MAP_W - half - 0.5
            y = self.rng.uniform(half + 1, C.MAP_H - half - 1)
        else:
            y = half + 0.5 if side == 2 else C.MAP_H - half - 0.5
            x = self.rng.uniform(half + 1, C.MAP_W - half - 1)
        return (x, y)

    def round_clear(self):
        """웨이브(라운드)의 적을 모두 처치."""
        # [4주차] 진행 저장 삭제 (이어하기 X)
        # [4주차] 건축물·지뢰는 웨이브가 끝나도 남김 (회의 결정: 건축가가 배치한 건축물은 웨이브 동안 유지,
        #   팀 저장소: 스테이지가 바뀔 때만 제거). 한 판 = 5웨이브이므로 새 게임(start_game)에서만 지워짐
        self.field.bullets.clear()
        self.field.puddles.clear()
        for p in self.players.values():
            if not p.alive:
                self._revive(p)  # 쓰러진 사람은 웨이브가 끝나야 부활
            p.ready = False
        if self.round >= C.ROUND_COUNT:
            self.start_extract()  # 5웨이브 클리어 → 헬기 탈출 (더 이상 증강 없음)
            return
        self.phase = P.PHASE_SHOP
        self.timer = C.BREAK_TIME
        self.refill_stone()  # [4주차] 돌은 쉬는 시간마다 다시 채워짐
        self.message(f"웨이브 {self.round} 클리어! 증강을 고르고 상점(B)에서 정비하세요 · Enter = 준비 완료")
        self.broadcast({"type": P.SHOP, "time_left": self.timer, "round": self.round})
        for p in self.players.values():
            p.reroll_tickets += 1
            self.grant_augment(p)  # [4주차] 웨이브 사이 쉬는 시간마다 증강 1번

    def start_extract(self):
        """최종 라운드 클리어 → 헬기 착륙 → 거점 근처에서 F로 탑승."""
        self.phase = P.PHASE_EXTRACT
        self.heli_stage, self.heli_t = "landing", 0.0
        self.message("모든 라운드 클리어! 헬기가 착륙하면 거점 위에서 F로 탑승하세요")

    def game_over(self, success, reason):
        self.phase = P.PHASE_GAME_OVER
        self.end_t = C.END_SCREEN_TIME
        for p in self.players.values():
            p.fire = False
        self.broadcast({"type": P.GAME_OVER, "success": success, "reason": reason, "round": self.round})
        print(f"[game] 게임 종료: {'성공' if success else '실패'} ({reason})")

    def reset_to_lobby(self):
        self.phase = P.PHASE_LOBBY
        self._new_field()
        self.schedule = []
        self.heli_stage = "idle"
        for p in self.players.values():
            p.in_world = False
            p.ready = False
            p.boarded = False
        self.broadcast(self.lobby_msg())

    # ------------------------------------------------------------
    # 매 틱 (server.py의 game_loop가 TICK_RATE마다 부름)
    # ------------------------------------------------------------
    def update(self, dt):
        """dt = 한 틱의 시간(초). 순서가 중요하다 (앞 단계가 바꾼 값을 뒤 단계가 읽음)."""
        self.tick += 1
        if self.phase == P.PHASE_LOBBY:
            return
        if self.phase == P.PHASE_GAME_OVER:
            self.end_t -= dt
            if self.end_t <= 0:
                self.reset_to_lobby()
            return

        self._update_phase(dt)  # 1) 단계 타이머·몬스터 등장
        if self.phase == P.PHASE_GAME_OVER:
            return
        for p in self.players.values():  # 2) 플레이어 이동·사격·쿨타임·부활
            self._update_player(p, dt)
        self.field.update(dt)  # 3) 몬스터·투사체·장판·폭발 (battlefield)
        for ev in self.field.take_events():
            self.broadcast(ev)
        for p in self.players.values():  # 4) 이번 틱에 쓰러진 플레이어
            if p.alive and p.in_world and p.hp <= 0:
                self._down(p)
        # [4주차] 전원이 쓰러지면 즉시 패배. 부활 증강으로 곧 일어날 사람(respawn_t > 0)이 있으면 아직 아님
        # (여러 명이 같은 틱에 쓰러져도 game_over를 한 번만 부르도록 반복문 밖에서 검사)
        in_world = [p for p in self.players.values() if p.in_world]
        if in_world and not any(p.alive or p.respawn_t > 0 for p in in_world):
            self.broadcast(self.state_msg())
            self.game_over(False, P.GO_ALL_DOWN)
            return

        if self.field.game_over_reason:  # 5) 패배: 거점 파괴 / 보스 도달
            self.broadcast(self.state_msg())
            self.game_over(False, self.field.game_over_reason)
            return
        if (self.phase == P.PHASE_BATTLE and self.elapsed >= C.ROUNDS[self.round - 1]["duration"]
                and not self.schedule and not self.field.monsters):
            self.round_clear()  # 6) 클리어: 시간이 지나고 남은 적을 모두 잡음

        self.broadcast(self.state_msg())  # 7) 상태 방송
        if self.tick % C.STATUS_EVERY == 0:
            for p in self.players.values():
                self.to(p.id, self.status_msg(p))

    def _update_phase(self, dt):
        if self.phase == P.PHASE_PREPARE:
            self.timer -= dt
            if self.timer <= 0:
                self.start_round(self.round)
        elif self.phase == P.PHASE_BATTLE:
            self.elapsed += dt
            self.timer = max(0.0, C.ROUNDS[self.round - 1]["duration"] - self.elapsed)
            while self.schedule and self.schedule[0][0] <= self.elapsed:
                _, kind = self.schedule.pop(0)
                self.field.spawn(kind, self._edge_point(kind))
        elif self.phase == P.PHASE_SHOP:
            self.timer -= dt
            if self.timer <= 0:
                self.start_round(self.round + 1)
        elif self.phase == P.PHASE_EXTRACT:
            self.heli_t += dt
            if self.heli_stage == "landing" and self.heli_t >= C.HELI_LANDING_TIME:
                self.heli_stage, self.heli_t = "landed", 0.0
            elif self.heli_stage == "departing" and self.heli_t >= C.HELI_DEPART_TIME:
                self.game_over(True, P.GO_EXTRACTED)

    def _update_player(self, p, dt):
        if not p.in_world:
            return
        p.skill_cd = [max(0.0, c - dt) for c in p.skill_cd]
        p.fire_cd = max(0.0, p.fire_cd - dt)
        p.interact_cd = max(0.0, p.interact_cd - dt)
        if p.shield_t > 0:
            p.shield_t -= dt
            if p.shield_t <= 0:
                p.shield = 0.0
        self._update_augments(p, dt)  # [4주차] 버프 시간 감소 + 자동 발동 증강
        if not p.alive:
            # [4주차] 부활 증강을 쓴 경우만 타이머가 돎. 0이면 웨이브 클리어(round_clear)까지 부활 없음
            if p.respawn_t > 0:
                p.respawn_t -= dt
                if p.respawn_t <= 0:
                    self._revive(p)
            return
        if p.boarded:
            return
        # 이동 (넉백 중이면 battlefield가 밀고 있으므로 입력 무시)
        if p.kb_t <= 0:
            d = Vec(p.mx, p.my)
            if d.length_squared() > 1e-9:
                d = d.normalize() * (p.speed * dt)  # 대각선도 같은 속도
                self._move(p, d.x, d.y)
        # 사격 (연사 간격은 서버가 셈 → 조작한 클라가 입력을 많이 보내도 빨라지지 않음)
        if "charge_shot" in p.perks:
            self._update_charge(p, dt)  # [4주차] 정찰가 차지샷: 누르는 동안 모으고 떼면 발사
        elif p.fire and p.fire_cd <= 0:
            self._shoot(p)

    def _shoot(self, p, mul=1.0, pierce=0):
        """[4주차] 총 한 번 쏘기 (일반 사격·차지샷이 같이 씀). 아킴보 중이면 양옆으로 두 발
        [수정] 샷건처럼 pellets가 있는 무기는 한 번에 여러 발을 부채꼴로 쏨"""
        w = p.weapon
        p.fire_cd = 1.0 / (w["rate"] * p.rate_mul)
        far = C.SCOUT_FAR_BONUS if p.character == "scout" else 0.0
        aim = self._aim_vec(p)
        dmg = p.bullet_damage() * mul
        pellets = w.get("pellets", 1)  # [수정] 한 번에 나가는 탄 수 (샷건 3, 나머지 1)
        for i in range(pellets):
            # [수정] 가운데 탄은 조준 방향, 나머지는 spread도씩 양옆으로 (3발이면 -10°, 0°, +10°)
            d = aim.rotate(w.get("spread", 0) * (i - (pellets - 1) / 2))
            if p.buffs.get("akimbo", 0) > 0:
                # 공격가 「아킴보」: 같은 총을 하나 더 든 것처럼 조준선 양옆에서 한 발씩
                side = Vec(-d.y, d.x) * p.perks["akimbo"]["spread"]
                for offset in (side, side * -1):
                    self.field.add_player_bullet(p, d, dmg, w["range"], far, pierce,
                                                 start=(p.x + offset.x, p.y + offset.y))
            else:
                self.field.add_player_bullet(p, d, dmg, w["range"], far, pierce)

    def _update_charge(self, p, dt):
        """[4주차] 정찰가 「차지샷」. 클라이언트는 평소처럼 fire(누르는 중)만 보내고 서버가 시간을 셈.
        누르는 동안은 쏘지 않고 모으다가, 떼는 순간 한 발: CHARGE_TIME 이상이면 강한 관통탄"""
        if p.fire:
            p.charge_t += dt
        elif p.charge_t > 0:
            if p.fire_cd <= 0:
                cfg = p.perks["charge_shot"]
                if p.charge_t >= C.CHARGE_TIME:
                    self._shoot(p, cfg["mul"], cfg["pierce"])
                else:
                    self._shoot(p)  # 짧게 누르면 일반 탄
            p.charge_t = 0.0

    def _blocked(self, p, x, y):
        """반지름 p.radius인 원이 (x, y)에 있을 때 거점·벽과 겹치는지."""
        pos = Vec(x, y)
        if self.field.base.circle_hits(pos, p.radius - 1e-6):
            return True
        cx, cy = int(x), int(y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                s = self.field.structures.get((cx + dx, cy + dy))
                if s is not None and s.box.circle_hits(pos, p.radius - 1e-6):
                    return True
        return False

    def _move(self, p, dx, dy):
        """x축, y축을 따로 움직여서 벽에 비스듬히 부딪히면 미끄러지게."""
        nx = clamp(p.x + dx, p.radius, C.MAP_W - p.radius)
        if not self._blocked(p, nx, p.y):
            p.x = nx
        ny = clamp(p.y + dy, p.radius, C.MAP_H - p.radius)
        if not self._blocked(p, p.x, ny):
            p.y = ny

    def _down(self, p):
        p.alive = False
        p.hp = 0.0
        p.fire = False
        p.shield = 0.0
        p.charge_t = 0.0
        p.buffs.clear()  # [4주차] 쓰러지면 버프(은신·무적 등)도 끝남
        self.event(P.EV_PLAYER_DOWN, player=p.id, name=p.name)
        if p.extra_life > 0:  # [4주차] 공통 「부활」 증강이 있을 때만 몇 초 뒤 일어남
            p.extra_life -= 1
            p.respawn_t = C.RESPAWN_TIME
            self.message(f"{p.name} 님이 쓰러졌습니다 (부활 증강: {C.RESPAWN_TIME:.0f}초 뒤 부활)")
        else:  # [4주차] 회의 결정: 그 웨이브가 끝날 때까지 부활 불가
            p.respawn_t = 0.0
            self.message(f"{p.name} 님이 쓰러졌습니다 (웨이브 클리어 후 부활)")
        if self.phase == P.PHASE_EXTRACT:
            self._check_all_boarded()

    def _revive(self, p):
        p.alive = True
        p.hp = p.max_hp
        p.respawn_t = 0.0
        p.kb_t = 0.0
        ids = list(self.players)
        p.x, p.y = self._spawn_point(ids.index(p.id) if p.id in ids else 0, len(ids))

    # ------------------------------------------------------------
    # 메시지 만들기
    # ------------------------------------------------------------
    def state_msg(self):
        remaining = len(self.field.monsters) + len(self.schedule)
        return {
            "type": P.STATE,
            "tick": self.tick,
            "phase": self.phase,
            "round": self.round,
            "rounds_total": C.ROUND_COUNT,
            "time_left": round(self.timer, 1),
            "remaining": remaining,
            "helicopter_stage": self.heli_stage,
            "unlocked_rounds": self.unlocked_rounds(),
            "core_hp": round(max(self.field.base_hp, 0)),
            "core_max_hp": self.field.base_max_hp,
            "players": [p.state_row() for p in self.players.values() if p.in_world],
            "boarded": [p.id for p in self.players.values() if p.boarded],
            # [4주차] 맵의 돌 지점 [cx, cy, 남은 양] (예전 이름 resources)
            "stones": [[c[0], c[1], a] for c, a in self.stone_nodes.items() if a > 0],
            # monsters, bosses, lanes, cones, base, structures, bullets, lobs, puddles, mines
            **self.field.state_fields(),
        }

    def status_msg(self, p):
        """본인에게만 보내는 상태 (골드·경험치·스킬·상점)."""
        skills = []
        for slot, (key, skill) in enumerate(zip("QE", p.skills)):
            cfg = C.SKILLS[skill]
            skills.append({"id": skill, "name": cfg["name"], "key": key, "icon": cfg["icon"],
                           "cooldown": round(p.skill_cd[slot], 1), "ready": p.skill_cd[slot] <= 0})
        allowed = {}
        for item in C.data("shop")["items"]:
            ok = self.phase == P.PHASE_SHOP and p.gold >= item["price"]
            if item["effect"] in UPGRADE_EFFECTS:
                ok = ok and p.purchases.get(item["key"], 0) < C.UPGRADE_LIMIT
            allowed[item["key"]] = ok
        for row in C.data("weapons")["weapons"]:
            allowed[row["key"]] = (self.phase == P.PHASE_SHOP and p.gold >= row["price"]
                                   and row["key"] not in p.weapons)
        near_base = Vec(C.BASE_CENTER).distance_to((p.x, p.y)) <= C.BOARD_RANGE
        return {
            "type": P.MY_STATUS,
            "hp": round(p.hp), "max_hp": round(p.max_hp),
            "xp": p.xp, "required_xp": p.required_xp, "level": p.level,
            "gold": p.gold, "stone": p.stone,  # [4주차] 건축 재화 = 돌
            "max_level": C.MAX_LEVEL,
            "character": p.character,
            "character_state": "alive" if p.alive else "dead",
            "respawn": round(p.respawn_t, 1),
            "shield": round(p.shield),
            "skills": skills,
            "weapon": p.weapon["name"], "weapons": list(p.weapons),
            "can_build": p.can_build,
            # [4주차] 지을 수 있는 건축물과 종류별 돌 비용 (클라이언트는 R키로 종류를 바꿈)
            "build_kinds": list(p.build_kinds),
            "build_costs": {k: C.build_cost(k, p.character) for k in p.build_kinds},
            "augments": list(p.taken),  # [4주차] 고른 증강 id
            "buffs": {k: round(t, 1) for k, t in p.buffs.items()},  # [4주차] 켜져 있는 시간 제한 효과
            "purchases": dict(p.purchases),
            "upgrade_limits": {k: C.UPGRADE_LIMIT for k in UPGRADE_KEYS},
            "purchase_allowed": allowed,
            "can_board": self.heli_stage == "landed" and near_base and p.alive and not p.boarded,
            "boarded": p.boarded,
            "ready": p.ready,
            "pending_augments": p.pending_augments,
        }


# [4주차] 증강 효과 이름 목록 (augments.json의 effect_type은 이 안에 있어야 함, 시험에서 확인)
AUGMENT_EFFECTS = {
    "grenade_rounds", "swap_power", "slow_rounds", "lifesteal", "akimbo",  # 공격가
    "guard_ally", "hp_power", "invincible", "taunt_all", "thorns",  # 탱커
    "charge_shot", "dodge", "stealth", "mark", "knockback",  # 정찰가
    "more_builds", "detonate", "repair_drone", "base_blast", "base_guard",  # 건축가
    "delay_triple", "extra_life", "gold_rush",  # 공통
}

# 반복 구매하는 강화 상품 (최대 구매 횟수가 있음)
UPGRADE_EFFECTS = {"max_health", "speed", "attack_damage_multiplier", "damage_reduction"}
UPGRADE_KEYS = [item["key"] for item in C.data("shop")["items"] if item["effect"] in UPGRADE_EFFECTS]
