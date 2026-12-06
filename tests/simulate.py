"""화면·네트워크 없이 Game만 돌려 보는 시뮬레이션 (밸런스·흐름 확인용).

실행 (pewpew_complete 폴더에서):
    python -m tests.simulate            # 2명
    python -m tests.simulate 4          # 4명
    python -m tests.simulate 1 idle     # 1명, 아무것도 안 하는 봇 (패배 확인)
([4주차] 이어하기가 없어져 항상 1웨이브부터 시작하므로 시작 라운드 인자를 뺌)

봇 규칙: 거점 근처를 지키며 가장 가까운 몬스터를 조준해 쏘고, 스킬을 쿨마다 쓰고,
상점에서는 공격력 강화를 사고 증강은 첫 카드를 고르고 Enter(준비)를 누른다.
[4주차] 증강은 준비 시간(1웨이브 전)과 쉬는 시간에 나오므로 두 단계 모두에서 고른다.
"""

import math
import sys

from common import config as C
from common import protocol as P
from server.game import Game, GameError

CHARS = ["assault", "tank", "scout", "engineer"]


def run(n_players=2, idle=False, max_minutes=12, seed=7, verbose=True):
    g = Game(seed=seed)  # [4주차] 진행 저장이 없어져 progress_path·max_cleared를 뺌
    for pid in range(1, n_players + 1):
        g.on_join(pid, {"type": P.JOIN, "name": f"봇{pid}", "version": P.GAME_VERSION})
        g.on_select_character(pid, {"character": CHARS[(pid - 1) % 4]})
    for pid in range(1, n_players + 1):
        g.on_ready(pid, {"ready": True})
    assert g.phase == P.PHASE_PREPARE, g.phase

    result, log_round = None, None
    seq = 0
    for tick in range(int(max_minutes * 60 * C.TICK_RATE)):
        for p in list(g.players.values()):
            seq += 1
            msg = {"seq": seq, "move_x": 0, "move_y": 0, "aim": p.aim, "fire": False}
            if not idle and p.alive:
                # 가장 가까운 몬스터에게 사거리 80%까지 다가가되, 거점에서 12타일 밖으로는 안 나감
                cx, cy = C.BASE_CENTER
                dx, dy = cx - p.x, cy - p.y
                monsters = [m for m in g.field.monsters if not m.remove]
                if math.hypot(dx, dy) > 3 and not monsters:
                    msg["move_x"], msg["move_y"] = dx, dy
                if monsters:
                    # 거점을 멀리서 때리는 저격형·포격형을 먼저 (사람이 하는 것처럼)
                    far = [m for m in monsters if m.KIND in ("sniper", "artillery")]
                    m = min(far or monsters, key=lambda m: m.pos.distance_to((p.x, p.y)))
                    dist = m.pos.distance_to((p.x, p.y))
                    msg["aim"] = math.atan2(m.pos.y - p.y, m.pos.x - p.x)
                    msg["fire"] = dist < p.weapon["range"]
                    if dist > p.weapon["range"] * 0.8 and m.pos.distance_to((cx, cy)) < 16:
                        msg["move_x"], msg["move_y"] = m.pos.x - p.x, m.pos.y - p.y
                    for slot in (0, 1):
                        if p.skill_cd[slot] <= 0 and p.skills[slot] != "swap":
                            try:
                                g.on_skill(p.id, {"slot": slot})
                            except GameError:
                                pass
            g.on_input(p.id, msg)
            while p.augment_offers and g.phase in (P.PHASE_PREPARE, P.PHASE_SHOP):
                g.on_choose_augment(p.id, {"index": 0})  # [4주차] 준비 시간에도 증강을 고름
            if g.phase == P.PHASE_SHOP:
                for item in ("ammo", "shield", "vitality", "heal"):
                    try:
                        g.on_buy(p.id, {"item": item})
                    except GameError:
                        pass
                if not p.ready:
                    g.on_ready(p.id, {"ready": True})
            if g.phase == P.PHASE_EXTRACT and g.heli_stage == "landed":
                p.x, p.y = C.BASE_CENTER[0], C.BASE_CENTER[1] - 1.2
                try:
                    g.on_interact(p.id, {})
                except GameError:
                    pass
        g.update(C.DT)
        for target, msg in g.take_outbox():
            if msg["type"] == P.GAME_OVER:
                result = msg
            elif msg["type"] == P.STAGE_START and verbose and msg["round"] != log_round:
                log_round = msg["round"]
            elif msg["type"] == P.SHOP and verbose:
                ps = ", ".join(f"{p.character} Lv{p.level} {p.gold}G" for p in g.players.values())
                print(f"  {tick / 30:6.1f}s 라운드 {msg['round']} 클리어 | 거점 {g.field.base_hp:.0f} | {ps}")
        if result:
            break
    if verbose:
        print(f"  결과: {result} / {tick / 30:.1f}초, 거점 {g.field.base_hp:.0f}")
    return result, g


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    run(n, idle=len(sys.argv) > 2 and sys.argv[2] == "idle")
