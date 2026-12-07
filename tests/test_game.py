"""게임 규칙·네트워크 자동 시험 (pygame 없이 실행됨).

실행 (pewpew_complete 폴더에서):
    python -m unittest -v
"""

import random
import socket
import threading
import time
import unittest

from common import config as C
from common import protocol as P
from server.game import Game, GameError
from server.server import Server
from tests.simulate import run


def new_game(*characters):
    """플레이어를 넣고 모두 준비시켜 준비(prepare) 단계까지 만든 Game."""
    g = Game(seed=1)  # [4주차] 진행 저장 삭제 → progress_path 없음
    for pid, ch in enumerate(characters, 1):
        g.on_join(pid, {"name": f"p{pid}", "version": P.GAME_VERSION})
        g.on_select_character(pid, {"character": ch})
    for pid in range(1, len(characters) + 1):
        g.on_ready(pid, {"ready": True})
    g.take_outbox()
    return g


def clear_wave(g):
    """[4주차] 지금 웨이브를 바로 클리어시킴 (몬스터·일정 비우고 시간 지나게)."""
    g.field.monsters.clear()
    g.schedule.clear()
    g.elapsed = 10 ** 3
    g.update(C.DT)


def card(card_id):
    """[4주차] augments.json에서 id로 카드 찾기."""
    return next(c for c in C.data("augments")["choices"] if c["id"] == card_id)


def codes(g, pid):
    return [m.get("code") for t, m in g.take_outbox() if t == pid and m["type"] == P.ERROR]


class LobbyTest(unittest.TestCase):
    def test_version_and_room_full(self):
        g = Game()
        with self.assertRaises(GameError) as e:
            g.on_join(1, {"name": "a", "version": "0.0.1"})
        self.assertEqual(e.exception.code, P.ERR_VERSION)
        for pid in range(1, C.MAX_PLAYERS + 1):
            g.on_join(pid, {"name": f"p{pid}", "version": P.GAME_VERSION})
        with self.assertRaises(GameError) as e:
            g.on_join(99, {"name": "x", "version": P.GAME_VERSION})
        self.assertEqual(e.exception.code, P.ERR_ROOM_FULL)

    def test_ready_needs_character_and_always_round_one(self):
        g = Game()
        g.on_join(1, {"name": "a", "version": P.GAME_VERSION})
        g.on_join(2, {"name": "b", "version": P.GAME_VERSION})
        with self.assertRaises(GameError):
            g.on_ready(1, {"ready": True})  # 캐릭터를 안 고름
        g.on_select_character(1, {"character": "tank"})
        g.on_select_character(2, {"character": "scout"})
        g.on_ready(1, {"ready": True, "round": 3})
        self.assertEqual(g.phase, P.PHASE_LOBBY)  # 한 명만 준비
        g.on_ready(2, {"ready": True, "round": 2})
        self.assertEqual(g.phase, P.PHASE_PREPARE)
        self.assertEqual(g.round, 1)  # [4주차] 이어하기 X: 보낸 round는 무시하고 1웨이브부터
        self.assertEqual(g.unlocked_rounds(), [1])

    def test_everyone_leaves_resets(self):
        g = new_game("tank")
        g.on_disconnect(1)
        self.assertEqual(g.phase, P.PHASE_LOBBY)

    def test_disconnect_ends_game(self):
        """[4주차] 누군가 튕기면 게임 종료."""
        g = new_game("tank", "scout")
        g.on_disconnect(2)
        self.assertEqual(g.phase, P.PHASE_GAME_OVER)
        over = [m for _, m in g.take_outbox() if m["type"] == P.GAME_OVER]
        self.assertEqual(over[0]["reason"], P.GO_DISCONNECTED)

    def test_cannot_join_during_game(self):
        """[4주차] 전투 도중 참가 X."""
        g = new_game("tank")
        with self.assertRaises(GameError) as e:
            g.on_join(9, {"name": "late", "version": P.GAME_VERSION})
        self.assertEqual(e.exception.code, P.ERR_WRONG_PHASE)


class RuleTest(unittest.TestCase):
    def test_input_is_clamped(self):
        g = new_game("scout")
        p = g.players[1]
        g.on_input(1, {"seq": 1, "move_x": 99, "move_y": 0, "aim": 0, "fire": False})
        self.assertEqual(p.mx, 1.0)
        x0 = p.x
        g.update(C.DT)
        self.assertAlmostEqual(p.x - x0, p.speed * C.DT, places=4)
        g.on_input(1, {"seq": 0, "move_x": -1, "move_y": 0})  # 옛 순번은 무시
        self.assertEqual(p.mx, 1.0)

    def test_build_rules(self):
        g = new_game("assault", "engineer")
        a, e = g.players[1], g.players[2]
        with self.assertRaises(GameError) as err:
            g.on_build(1, {"x": a.x + 2, "y": a.y})
        self.assertEqual(err.exception.code, P.ERR_CANNOT_BUILD)
        e.x, e.y = 5.5, 5.5
        with self.assertRaises(GameError) as err:
            g.on_build(2, {"x": 15, "y": 5})
        self.assertEqual(err.exception.code, P.ERR_TOO_FAR)
        before = e.stone
        g.on_build(2, {"x": 7.2, "y": 5.4})
        self.assertIn((7, 5), g.field.structures)
        self.assertEqual(before - e.stone, C.build_cost("wall", "engineer"))  # [4주차] 돌, 건축가 절반
        with self.assertRaises(GameError) as err:
            g.on_build(2, {"x": 8.5, "y": 5.5, "kind": "turret"})  # [4주차] 건축 확장 증강 없음
        self.assertEqual(err.exception.code, P.ERR_CANNOT_BUILD)
        with self.assertRaises(GameError) as err:
            g.on_build(2, {"x": 7.5, "y": 5.5})  # 같은 칸
        self.assertEqual(err.exception.code, P.ERR_BLOCKED)
        e.x, e.y = C.BASE_CENTER[0] - 2.5, C.BASE_CENTER[1]
        with self.assertRaises(GameError) as err:
            g.on_build(2, {"x": C.BASE_X + 0.5, "y": C.BASE_Y + 0.5})  # 거점 위
        self.assertEqual(err.exception.code, P.ERR_BLOCKED)

    def test_wall_blocks_player(self):
        g = new_game("engineer")
        p = g.players[1]
        p.x, p.y = 5.5, 5.5
        g.on_build(1, {"x": 7.5, "y": 5.5})
        g.on_input(1, {"seq": 1, "move_x": 1, "move_y": 0})
        for _ in range(60):
            g.update(C.DT)
        self.assertLessEqual(p.x, 7 - p.radius + 1e-6)

    def test_gather_and_stone_regenerates(self):
        """[4주차] 돌은 다 캐면 0이 되지만, 쉬는 시간에 다시 채워짐."""
        g = new_game("tank")
        p = g.players[1]
        cell = next(iter(g.stone_nodes))
        p.x, p.y = cell[0] + 0.5, cell[1] + 1.4
        total = 0
        for _ in range(10):
            p.interact_cd = 0
            try:
                g.on_interact(1, {})
            except GameError as e:
                self.assertEqual(e.code, P.ERR_NOTHING)
                break
        self.assertEqual(g.stone_nodes[cell], 0)
        self.assertEqual(p.stone, C.START_STONE + C.STONE_AMOUNT)
        g.start_round(1)
        clear_wave(g)
        self.assertEqual(g.phase, P.PHASE_SHOP)
        self.assertEqual(g.stone_nodes[cell], C.STONE_AMOUNT)

    def test_skill_cooldown(self):
        g = new_game("tank")
        g.on_skill(1, {"slot": 0})
        self.assertGreater(g.players[1].shield, 0)
        with self.assertRaises(GameError) as e:
            g.on_skill(1, {"slot": 0})
        self.assertEqual(e.exception.code, P.ERR_COOLDOWN)

    def test_kill_reward_shared(self):
        g = new_game("tank", "scout")
        g.start_round(1)
        m = g.field.spawn(P.MK_BASE_MELEE, (2, 2))
        m.take_damage(10 ** 6, m.pos)
        g.update(C.DT)
        golds = {p.gold for p in g.players.values()}
        self.assertEqual(len(golds), 1)  # 모두 같은 양
        self.assertGreater(golds.pop(), C.data("progression")["starting_money"])

    def test_shop_only_in_shop_phase_and_limit(self):
        g = new_game("tank")
        with self.assertRaises(GameError):
            g.on_buy(1, {"item": "ammo"})
        g.players[1].augment_offers.clear()  # 준비 시간 증강은 이 시험에서 안 고름
        g.players[1].pending_augments = 0
        g.start_round(1)
        clear_wave(g)
        self.assertEqual(g.phase, P.PHASE_SHOP)
        p = g.players[1]
        p.gold = 10 ** 6
        for _ in range(C.UPGRADE_LIMIT):
            g.on_buy(1, {"item": "ammo"})
        with self.assertRaises(GameError) as e:
            g.on_buy(1, {"item": "ammo"})
        self.assertEqual(e.exception.code, P.ERR_LIMIT)
        self.assertGreater(p.dmg_mul, 1.0)
        self.assertTrue(p.augment_offers)  # 라운드 클리어 → 증강 카드
        pending = p.pending_augments
        g.on_choose_augment(1, {"index": 0})
        self.assertEqual(p.pending_augments, pending - 1)

    def test_structures_stay_after_wave(self):
        """[4주차] 건축물은 웨이브가 끝나도 남음 (새 게임에서만 지워짐)."""
        g = new_game("engineer")
        p = g.players[1]
        p.x, p.y = 5.5, 5.5
        g.on_build(1, {"x": 7.5, "y": 5.5})
        g.start_round(1)
        clear_wave(g)
        self.assertIn((7, 5), g.field.structures)

    def test_damage_formula_and_tank_defense(self):
        from server.battlefield import calc_damage
        self.assertAlmostEqual(calc_damage(10, 0), 10)
        self.assertAlmostEqual(calc_damage(10, 10), 5)


class Week4Test(unittest.TestCase):
    """[4주차] 회의에서 바뀐 규칙: 증강 일정·직업별 증강·레벨 3·부활·전원 사망·건축물 종류."""

    def test_augment_data_is_valid(self):
        from server.game import AUGMENT_EFFECTS
        cards = C.data("augments")["choices"]
        for cls in ("assault", "tank", "scout", "engineer"):
            self.assertEqual(sum(c["class"] == cls for c in cards), 5)  # 직업별 5개
        self.assertEqual(sum(c["class"] == "common" for c in cards), 3)  # 공통 3개
        for c in cards:
            self.assertIn(c["effect_type"], AUGMENT_EFFECTS)  # 오타가 있으면 여기서 걸림

    def test_augment_schedule_prepare_and_each_break(self):
        """1웨이브 전에 1번 + 웨이브 사이 쉬는 시간마다 1번 = 5웨이브 기준 총 5번."""
        g = new_game("tank")
        p = g.players[1]
        picks = 0
        for wave in range(1, C.ROUND_COUNT + 1):
            self.assertTrue(p.augment_offers, f"웨이브 {wave} 전에 증강이 와야 함")
            # 「인내」(다음에 3번)는 횟수를 바꾸므로 이 시험에서는 고르지 않음
            index = next(i for i, c in enumerate(p.augment_offers) if c["id"] != "delay_triple")
            g.on_choose_augment(1, {"index": index})
            picks += 1
            self.assertFalse(p.augment_offers)  # 한 번에 1개
            g.start_round(wave)
            clear_wave(g)
        self.assertEqual(g.phase, P.PHASE_EXTRACT)
        self.assertFalse(p.augment_offers)  # 5웨이브 클리어 후에는 없음
        self.assertEqual(picks, C.ROUND_COUNT)
        self.assertEqual(len(set(p.taken)), len(p.taken))  # 같은 증강을 두 번 고르지 않음

    def test_only_own_class_and_common_cards(self):
        g = new_game("scout")
        p = g.players[1]
        for c in p.augment_offers:  # [수정] 후보 = 카드 목록 (등급 없음)
            self.assertIn(c["class"], ("scout", "common"))

    def test_running_out_of_cards_does_not_hang(self):
        """남은 카드가 3장보다 적어도 멈추지 않고 있는 만큼만 보냄 (예전 while 재추첨은 무한 반복)."""
        g = new_game("tank")
        p = g.players[1]
        p.augment_offers = []
        pool = g.augment_pool(p)
        p.taken = [c["id"] for c in pool[:-1]]  # 한 장만 남김
        p.pending_augments = 1
        g.send_augment_offer(p)
        self.assertEqual(len(p.augment_offers), 1)
        p.taken.append(p.augment_offers[0]["id"])
        p.augment_offers = []
        g.send_augment_offer(p)  # 남은 카드 0장
        self.assertEqual(p.augment_offers, [])
        self.assertEqual(p.pending_augments, 0)

    def test_level_up_gives_no_augment_and_caps_at_3(self):
        g = new_game("tank")
        p = g.players[1]
        pending = p.pending_augments
        g.give_xp(p, 10 ** 6)
        self.assertEqual(p.level, C.MAX_LEVEL)
        self.assertEqual(p.pending_augments, pending)

    def test_no_respawn_until_wave_clear_and_all_down_loses(self):
        g = new_game("tank", "scout")
        g.start_round(1)
        a, b = g.players[1], g.players[2]
        a.hp = 0
        for _ in range(int(10 * C.TICK_RATE)):  # 10초가 지나도
            g.update(C.DT)
            g.field.monsters.clear()
            g.schedule.clear()
        self.assertFalse(a.alive)  # 부활 안 함
        clear_wave(g)
        self.assertTrue(a.alive)  # 웨이브 클리어 → 부활
        g.start_round(2)
        a.hp = b.hp = 0
        g.update(C.DT)
        self.assertEqual(g.phase, P.PHASE_GAME_OVER)  # 전원 쓰러짐 → 즉시 패배
        over = [m for _, m in g.take_outbox() if m["type"] == P.GAME_OVER]
        self.assertEqual(over[-1]["reason"], P.GO_ALL_DOWN)

    def test_extra_life_revives_once(self):
        g = new_game("tank", "scout")
        a = g.players[1]
        g.apply_augment(a, card("extra_life"))
        g.start_round(1)
        a.hp = 0
        g.update(C.DT)
        self.assertGreater(a.respawn_t, 0)
        for _ in range(int((C.RESPAWN_TIME + 1) * C.TICK_RATE)):
            g.field.monsters.clear()
            g.update(C.DT)
        self.assertTrue(a.alive)

    def test_more_builds_turret_shoots(self):
        g = new_game("engineer")
        p = g.players[1]
        g.apply_augment(p, card("more_builds"))
        p.x, p.y, p.stone = 5.5, 5.5, 100
        g.on_build(1, {"x": 7.5, "y": 5.5, "kind": "turret"})
        self.assertEqual(g.field.structures[(7, 5)].kind, "turret")
        g.start_round(1)
        g.schedule.clear()
        m = g.field.spawn(P.MK_BASE_MELEE, (10.5, 5.5))
        hp = m.hp
        for _ in range(C.TICK_RATE):
            g.update(C.DT)
        self.assertLess(m.hp, hp)  # 포탑이 쏨

    def test_dodge_and_invincible(self):
        g = new_game("tank")
        p = g.players[1]
        p.buffs["invincible"] = 1.0
        self.assertEqual(p.apply_damage(50), 0.0)
        p.buffs.clear()
        p.perks["dodge"] = {"chance": 1.0}
        self.assertEqual(p.apply_damage(50), 0.0)

    def test_charge_shot_pierces(self):
        g = new_game("scout")
        p = g.players[1]
        g.apply_augment(p, card("charge_shot"))
        g.start_round(1)
        g.schedule.clear()
        p.x, p.y, p.aim = 5.0, 5.0, 0.0
        ms = [g.field.spawn(P.MK_BASE_MELEE, (x, 5.0)) for x in (7.0, 8.0)]
        for m in ms:
            m.spd = 0  # 움직이지 않게
        hps = [m.hp for m in ms]
        p.fire = True
        for _ in range(int(C.CHARGE_TIME * C.TICK_RATE) + 2):
            g._update_player(p, C.DT)  # 누르고 있는 동안은 안 쏨
        self.assertEqual(g.field.bullets, [])
        p.fire = False
        g._update_player(p, C.DT)  # 떼면 발사
        for _ in range(10):
            g.field.update_bullets(C.DT)
        self.assertTrue(all(m.hp < hp for m, hp in zip(ms, hps)))  # 두 마리 모두 맞음


class FullGameTest(unittest.TestCase):
    """봇 4명이 1라운드부터 헬기 탈출까지 / 아무것도 안 하면 거점이 파괴됨."""

    def test_four_bots_extract(self):
        # 증강 카드 뽑기가 무작위라 결과가 판마다 다름 → 6판 중 4판 이상 탈출 성공이면 통과
        wins = 0
        for t in range(6):
            random.seed(t)
            result, g = run(4, seed=100 + t, verbose=False)
            self.assertIsNotNone(result)  # 시간 안에 끝났는지 (멈추지 않음)
            if result["success"]:
                self.assertEqual(result["reason"], P.GO_EXTRACTED)
                self.assertEqual(result["round"], C.ROUND_COUNT)
                wins += 1
        self.assertGreaterEqual(wins, 4)

    def test_idle_loses(self):
        random.seed(0)
        result, g = run(1, idle=True, verbose=False)
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], P.GO_BASE_DESTROYED)


class NetworkTest(unittest.TestCase):
    """실제 소켓으로 서버에 두 명이 접속해 로비 → 게임 시작까지."""

    def test_two_clients_start(self):
        port = 56000 + random.randint(0, 999)
        server = Server(host="127.0.0.1", port=port, game=Game())
        threading.Thread(target=server.start, daemon=True).start()
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.1).close()
                break
            except OSError:
                time.sleep(0.05)
        socks = [socket.create_connection(("127.0.0.1", port), timeout=3) for _ in range(2)]
        try:
            ids = []
            for i, s in enumerate(socks):
                P.send_msg(s, {"type": P.JOIN, "name": f"c{i}", "version": P.GAME_VERSION})
                msg = P.recv_msg(s)
                self.assertEqual(msg["type"], P.WELCOME)
                ids.append(msg["id"])
            for s, ch in zip(socks, ("tank", "scout")):
                P.send_msg(s, {"type": P.SELECT_CHARACTER, "character": ch})
                P.send_msg(s, {"type": P.READY, "ready": True, "round": 1})
            seen = set()
            deadline = time.time() + 3
            while time.time() < deadline and P.STATE not in seen:
                seen.add(P.recv_msg(socks[0])["type"])
            self.assertIn(P.STAGE_START, seen)
            self.assertIn(P.STATE, seen)
            P.send_msg(socks[1], {"type": P.BUILD, "seq": 1, "x": 1, "y": 1})  # 정찰가: 너무 멂
            deadline = time.time() + 3
            got = None
            while time.time() < deadline and got is None:
                m = P.recv_msg(socks[1])
                if m["type"] == P.ERROR:
                    got = m
            self.assertEqual(got["code"], P.ERR_TOO_FAR)
        finally:
            server.running = False
            for s in socks:
                s.close()


if __name__ == "__main__":
    unittest.main()
