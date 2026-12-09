# [작성: AI(Claude)] 몬스터 시험: 도우미 run·new_game, BasicTest, SpecialTest, IronTest, NestTest
# 몬스터 시험 (화면 없이 logic만). 실행: python -m unittest test_logic
import random
import unittest

from pygame.math import Vector2 as Vec

import config as C
import monsters as M
from logic import Game

DT = 1 / 60


def run(game, seconds, shooting=False):
    for _ in range(int(seconds / DT)):
        game.update(DT, Vec(0, 0), game.player.aim, shooting)


def new_game():
    random.seed(1)
    g = Game()
    g.player.pos = Vec(100, 100) #거점(480, 320)에서 멀리
    return g


class BasicTest(unittest.TestCase):
    def test_runner_hits_base(self):
        g = new_game()
        g.spawn_monster("runner", g.base_pos + Vec(200, 0))
        run(g, 3)
        self.assertLess(g.base_hp, C.BASE_HP) #닿아서 초당 피해

    def test_chaser_follows_player(self):
        g = new_game()
        g.spawn_monster("chaser", g.player.pos + Vec(150, 0))
        run(g, 2)
        self.assertLess(g.player.hp, C.PLAYER_HP)
        self.assertEqual(g.base_hp, C.BASE_HP)

    def test_wall_blocks_and_breaks(self):
        g = new_game()
        g.build_wall(g.base_pos + Vec(100, 0))
        g.spawn_monster("runner", g.base_pos + Vec(200, 0))
        run(g, 2)
        self.assertEqual(g.base_hp, C.BASE_HP) #벽에 막힘
        self.assertLess(g.walls[0].hp, C.WALL_HP)
        run(g, 6)
        self.assertEqual(g.walls, []) #벽을 부수고
        self.assertLess(g.base_hp, C.BASE_HP) #거점까지 감

    def test_kill_gives_gold(self):
        g = new_game()
        m = g.spawn_monster("chaser", g.player.pos + Vec(200, 0))
        g.player.aim = Vec(1, 0)
        run(g, 1.5, shooting=True)
        self.assertTrue(m.dead)
        self.assertEqual(g.gold, 50 + C.MONSTERS["chaser"]["gold"])


class SpecialTest(unittest.TestCase):
    def test_transport_arrives(self):
        g = new_game()
        t = g.spawn_monster("transport", g.base_pos + Vec(200, 0))
        while not t.dead: #도착할 때까지
            run(g, DT)
        kinds = [m.kind for m in g.monsters]
        self.assertEqual(g.base_hp, C.BASE_HP - 50) #도착한 순간 큰 피해 한 번
        self.assertEqual(kinds.count("runner"), 5)
        self.assertNotIn("transport", kinds)
        self.assertEqual(g.gold, 50) #스스로 사라지면 골드 없음

    def test_transport_killed_spawns(self):
        g = new_game()
        m = g.spawn_monster("transport", Vec(800, 600))
        m.take_damage(g, 999)
        self.assertEqual([x.kind for x in g.monsters].count("runner"), 5)

    def test_suicide_fuse_and_chain(self):
        g = new_game()
        a = g.spawn_monster("suicide", g.player.pos + Vec(60, 0))
        run(g, 0.5)
        self.assertEqual(a.mode, "fuse")
        self.assertEqual(g.player.hp, C.PLAYER_HP)
        run(g, 2.0)
        self.assertTrue(a.dead)
        self.assertEqual(g.player.hp, C.PLAYER_HP - 35)
        #먼저 죽이면 바로 폭발, 옆의 자폭병도 연쇄 폭발
        b = g.spawn_monster("suicide", Vec(700, 500))
        c = g.spawn_monster("suicide", Vec(740, 500))
        b.take_damage(g, 999)
        self.assertTrue(c.hp < C.MONSTERS["suicide"]["hp"] and c.dead)
        self.assertEqual(sum(1 for e in g.effects if e["name"] == "explosion"), 3)

    def test_breaker_charge_pushes(self):
        g = new_game()
        b = g.spawn_monster("breaker", g.player.pos + Vec(150, 0))
        start = Vec(g.player.pos)
        run(g, 1.5)
        self.assertGreater(b.cooldown, 0) #돌진을 썼음
        self.assertLessEqual(g.player.hp, C.PLAYER_HP - 25)
        self.assertGreater(start.distance_to(g.player.pos), 50) #밀려남


class IronTest(unittest.TestCase):
    def test_front_armor(self):
        g = new_game()
        b = g.spawn_boss("iron", Vec(700, 500))
        b.face = Vec(1, 0)
        b.take_damage(g, 10, Vec(-1, 0)) #정면에서 날아온 총알
        front = b.max_hp - b.hp
        hp = b.hp
        b.take_damage(g, 10, Vec(1, 0)) #등 뒤
        back = hp - b.hp
        self.assertAlmostEqual(front, 3.0)
        self.assertAlmostEqual(back, 10.0)

    def test_wall_charge_stuns_and_breaks_plate(self):
        g = new_game()
        g.player.pos = Vec(150, 100) #거점(480, 320)과 떨어진 위쪽 줄에서
        g.build_wall(Vec(270, 100))
        b = g.spawn_boss("iron", Vec(470, 100))
        run(g, 4)
        self.assertEqual(b.mode, "stun")
        self.assertEqual(b.plates, 2)
        self.assertEqual(g.walls, [])
        hp = b.hp
        b.take_damage(g, 10, Vec(-1, 0)) #기절 중에는 정면도 그대로
        self.assertAlmostEqual(hp - b.hp, 10.0)

    def test_rage_after_three_plates(self):
        g = new_game()
        b = g.spawn_boss("iron", Vec(700, 500))
        for _ in range(3):
            b.break_plate(g)
        self.assertTrue(b.rage)
        self.assertEqual(b.warn_time(), C.IRON["rage_warn"])

    def test_base_charge(self):
        g = new_game()
        g.player.pos = Vec(40, 40) #멀리 (거점으로 감)
        b = g.spawn_boss("iron", g.base_pos + Vec(330, 0))
        run(g, 5)
        self.assertLessEqual(g.base_hp, C.BASE_HP - C.IRON["base_damage"])


class NestTest(unittest.TestCase):
    def test_emerge_no_hit_then_crater(self):
        g = new_game()
        n = g.spawn_boss("nest", g.nest_start_point(0))
        self.assertFalse(n.can_hit())
        n.take_damage(g, 100)
        self.assertEqual(n.hp, n.max_hp)
        run(g, C.NEST["emerge"] + 0.1)
        self.assertTrue(n.can_hit())
        self.assertTrue(any(e["name"] == "crater" for e in g.effects))

    def test_spiral_reaches_base_loses(self):
        g = new_game()
        g.player.pos = Vec(20, 20)
        g.spawn_boss("nest", g.nest_start_point(0))
        r0 = C.NEST["start_radius"]
        run(g, 30)
        n = [m for m in g.monsters if m.kind == "nest"][0]
        self.assertLess(n.pos.distance_to(g.base_pos), r0 - 30) #반경이 줄어듦
        run(g, 100)
        self.assertEqual(g.phase, "lose")

    def test_summon_suicide_no_gold(self):
        g = new_game()
        g.god = True
        g.player.pos = Vec(20, 20)
        g.spawn_boss("nest", g.nest_start_point(0))
        run(g, C.NEST["emerge"] + C.NEST["summon_every"] + 0.1)
        sui = [m for m in g.monsters if m.kind == "suicide"]
        self.assertEqual(len(sui), 3)
        self.assertTrue(all(m.gold == 0 for m in sui))

    def test_acid_cone(self):
        g = new_game()
        n = g.spawn_boss("nest", Vec(480, 100))
        n.set_mode("move")
        n.acid_cd = 0
        g.player.pos = n.pos + Vec(0, n.radius + 60) #사거리 안
        for _ in range(int(C.ACID["warn"] / DT) + 2):
            n.update_acid(g, DT)
        self.assertEqual(g.player.hp, C.PLAYER_HP - C.ACID["damage"])
        #예고가 고정된 뒤 옆으로 피하면 안 맞음
        n.acid_cd = 0
        for _ in range(int((C.ACID["warn"] - 0.3) / DT)):
            n.update_acid(g, DT)
        g.player.pos = n.pos + Vec(n.radius + 60, 0)
        for _ in range(int(0.5 / DT)):
            n.update_acid(g, DT)
        self.assertEqual(g.player.hp, C.PLAYER_HP - C.ACID["damage"])

    def test_split_and_fuse(self):
        g = new_game()
        g.god = True
        n = g.spawn_boss("nest", Vec(480, 100))
        n.set_mode("move")
        n.take_damage(g, 99999)
        splits = [m for m in g.monsters if m.kind == "split"]
        self.assertEqual(len(splits), 2)
        self.assertAlmostEqual(splits[0].max_hp, C.NEST["hp"] * 0.4)
        s = splits[0]
        s.set_mode("move")
        s.take_damage(g, 99999)
        self.assertEqual(s.mode, "fuse")
        self.assertFalse(s.can_hit()) #퓨즈 중 무적
        run(g, C.SPLIT["fuse"]["time"] + 0.1)
        self.assertTrue(s.dead)
        self.assertTrue(any(e["name"] == "split_explosion" for e in g.effects))



def kill_all(g):
    for m in list(g.monsters):
        if m.can_hit():
            m.take_damage(g, 99999, Vec(1, 0))


class WaveTest(unittest.TestCase):
    #웨이브 시험
    def test_wave1_elite_squad(self):
        g = new_game()
        g.god = True
        g.skip_break()
        run(g, DT)
        self.assertEqual(g.wave, 1)
        run(g, C.ELITES["armor"]["at"] + 0.1)
        self.assertEqual(len(g.warns), 1)
        warn_pos = Vec(g.warns[0]["pos"])
        run(g, C.WARN_TIME)
        self.assertEqual(len(g.elite_members), sum(C.ELITES["armor"]["members"].values()))
        self.assertTrue(all(m.pos.distance_to(warn_pos) < 120 for m in g.elite_members)) #예고한 자리에 뭉쳐서
        for m in g.elite_members:
            m.take_damage(g, 99999)
        run(g, DT)
        self.assertIn("격파", g.notice)

    def test_wave3_boss_warn_then_hunt(self):
        g = new_game()
        g.god = True
        g.wave = 2
        g.skip_break()
        run(g, DT)
        self.assertEqual(g.wave, 3)
        run(g, 10.1)
        self.assertEqual(g.warns[0]["kind"], "iron")
        pos = Vec(g.warns[0]["pos"])
        run(g, C.WARN_TIME)
        boss = [m for m in g.monsters if m.kind == "iron"][0]
        self.assertLess(boss.pos.distance_to(pos), 10) #예고한 자리에 등장
        boss.take_damage(g, 99999, Vec(1, 0))
        run(g, DT)
        self.assertIn("토벌 성공", g.notice)

    def test_full_game_win(self):
        g = new_game()
        g.god = True
        seen = set()
        for _ in range(int(900 / DT)):
            g.skip_break()
            g.update(DT, Vec(0, 0), g.player.aim, False)
            seen |= {m.kind for m in g.monsters}
            kill_all(g)
            if g.phase == "win":
                break
        self.assertEqual(g.phase, "win")
        self.assertEqual(g.wave, 5)
        self.assertTrue({"iron", "nest", "split"} <= seen)


if __name__ == "__main__":
    unittest.main()
