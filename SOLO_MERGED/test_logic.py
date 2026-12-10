# [작성: AI(Claude)] 몬스터 시험: 도우미 run·new_game, BasicTest, SpecialTest, IronTest, NestTest
# 몬스터 시험 (화면 없이 logic만). 실행: python -m unittest test_logic
# 좌표는 타일 단위 (SOLO_MONSTER 시험의 픽셀 값을 40으로 나눔). 거점은 BASE_CENTER (25, 25)
import random
import unittest

from pygame.math import Vector2 as Vec

import config as S
import monsters as M
from logic import Game

DT = 1 / 60
PLAYER_HP = S.CHARACTERS[S.DEFAULT_CHARACTER]["hp"]


def run(game, seconds, shooting=False):
    for _ in range(int(seconds / DT)):
        game.update(DT, game.player.aim, shooting)


def new_game(stage=1):
    random.seed(1)
    g = Game(stage=stage)
    g.player.pos.update(5, 5) #거점에서 멀리
    return g


class BasicTest(unittest.TestCase):
    def test_runner_hits_core(self):
        g = new_game()
        g.spawn_monster("runner", g.core_pos + Vec(5, 0))
        run(g, 3)
        self.assertLess(g.core_hp, S.CORE_HP) #닿아서 초당 피해

    def test_chaser_follows_player(self):
        g = new_game()
        g.spawn_monster("chaser", g.player.pos + Vec(3.75, 0))
        run(g, 2)
        self.assertLess(g.player.hp, PLAYER_HP)
        self.assertEqual(g.core_hp, S.CORE_HP)

    def test_wall_blocks_and_breaks(self):
        g = new_game()
        self.assertTrue(g.build_wall(g.core_pos + Vec(2.5, 0)))
        g.spawn_monster("runner", g.core_pos + Vec(5, 0))
        run(g, 2)
        self.assertEqual(g.core_hp, S.CORE_HP) #벽에 막힘
        self.assertLess(g.walls[0].hp, S.WALL_HP)
        run(g, 6)
        self.assertEqual(g.walls, []) #벽을 부수고
        self.assertLess(g.core_hp, S.CORE_HP) #거점까지 감

    def test_no_wall_on_core(self):
        g = new_game()
        self.assertFalse(g.build_wall(g.core_pos))

    def test_kill_gives_gold(self):
        g = new_game()
        m = g.spawn_monster("chaser", g.player.pos + Vec(5, 0))
        g.player.aim = Vec(1, 0)
        run(g, 1.5, shooting=True)
        self.assertTrue(m.dead)
        self.assertEqual(g.gold, S.START_GOLD + S.MONSTERS["chaser"]["gold"])


class SpecialTest(unittest.TestCase):
    def test_transport_arrives(self):
        g = new_game()
        t = g.spawn_monster("transport", g.core_pos + Vec(5, 0))
        while not t.dead: #도착할 때까지
            run(g, DT)
        kinds = [m.kind for m in g.monsters]
        self.assertEqual(g.core_hp, S.CORE_HP - 50) #도착한 순간 큰 피해 한 번
        self.assertEqual(kinds.count("runner"), 5)
        self.assertNotIn("transport", kinds)
        self.assertEqual(g.gold, S.START_GOLD) #스스로 사라지면 골드 없음

    def test_transport_killed_spawns(self):
        g = new_game()
        m = g.spawn_monster("transport", Vec(20, 15))
        m.take_damage(g, 999)
        self.assertEqual([x.kind for x in g.monsters].count("runner"), 5)

    def test_suicide_fuse_and_chain(self):
        g = new_game()
        a = g.spawn_monster("suicide", g.player.pos + Vec(1.5, 0))
        run(g, 0.5)
        self.assertEqual(a.mode, "fuse")
        self.assertEqual(g.player.hp, PLAYER_HP)
        run(g, 2.0)
        self.assertTrue(a.dead)
        self.assertEqual(g.player.hp, PLAYER_HP - 35)
        #먼저 죽이면 바로 폭발, 옆의 자폭병도 연쇄 폭발
        b = g.spawn_monster("suicide", Vec(17.5, 12.5))
        c = g.spawn_monster("suicide", Vec(18.5, 12.5))
        b.take_damage(g, 999)
        self.assertTrue(c.hp < S.MONSTERS["suicide"]["hp"] and c.dead)
        self.assertEqual(sum(1 for e in g.effects if e["name"] == "explosion"), 3)

    def test_breaker_charge_pushes(self):
        g = new_game()
        b = g.spawn_monster("breaker", g.player.pos + Vec(3.75, 0))
        start = Vec(g.player.pos)
        run(g, 0.5)
        self.assertEqual(b.mode, "warn") #멈추고 예고
        self.assertEqual(b.pos, g.player.pos + Vec(3.75, 0))
        self.assertEqual(g.player.hp, PLAYER_HP)
        run(g, 1.5)
        self.assertGreater(b.cooldown, 0) #돌진을 썼음
        self.assertLessEqual(g.player.hp, PLAYER_HP - 25)
        self.assertGreater(start.distance_to(g.player.pos), 1.25) #밀려남


    def test_breaker_dodge_after_lock(self):
        g = new_game()
        b = g.spawn_monster("breaker", g.player.pos + Vec(3.75, 0))
        c = S.MONSTERS["breaker"]["charge"]
        run(g, c["warn"] - c["lock"] + 0.05) #방향이 고정된 뒤
        g.player.pos.update(g.player.pos + Vec(0, 3)) #옆으로 피함
        run(g, 1.4)
        self.assertGreater(b.cooldown, 0) #돌진은 했지만
        self.assertEqual(g.player.hp, PLAYER_HP) #안 맞음


class IronTest(unittest.TestCase):
    def test_front_armor(self):
        g = new_game()
        b = g.spawn_boss("iron", Vec(17.5, 12.5))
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
        g.player.pos.update(3.75, 2.5) #거점과 떨어진 위쪽 줄에서
        g.build_wall(Vec(6.75, 2.5))
        b = g.spawn_boss("iron", Vec(11.75, 2.5))
        run(g, 4)
        self.assertEqual(b.mode, "stun")
        self.assertEqual(b.plates, 2)
        self.assertEqual(g.walls, [])
        hp = b.hp
        b.take_damage(g, 10, Vec(-1, 0)) #기절 중에는 정면도 그대로
        self.assertAlmostEqual(hp - b.hp, 10.0)

    def test_rage_after_three_plates(self):
        g = new_game()
        b = g.spawn_boss("iron", Vec(17.5, 12.5))
        for _ in range(3):
            b.break_plate(g)
        self.assertTrue(b.rage)
        self.assertEqual(b.warn_time(), S.IRON["rage_warn"])

    def test_core_charge(self):
        g = new_game()
        g.player.pos.update(1, 1) #멀리 (거점으로 감)
        g.spawn_boss("iron", g.core_pos + Vec(8.25, 0))
        run(g, 5)
        self.assertLessEqual(g.core_hp, S.CORE_HP - S.IRON["core_damage"])


class NestTest(unittest.TestCase):
    def test_emerge_no_hit_then_crater(self):
        g = new_game()
        n = g.spawn_boss("nest", g.nest_start_point(0))
        self.assertFalse(n.can_hit())
        n.take_damage(g, 100)
        self.assertEqual(n.hp, n.max_hp)
        run(g, S.NEST["emerge"] + 0.1)
        self.assertTrue(n.can_hit())
        self.assertTrue(any(e["name"] == "crater" for e in g.effects))

    def test_spiral_reaches_core_loses(self):
        g = new_game()
        g.god = False
        g.player.pos.update(0.5, 0.5)
        g.spawn_boss("nest", g.nest_start_point(0))
        r0 = S.NEST["start_radius"]
        run(g, 30)
        n = [m for m in g.monsters if m.kind == "nest"][0]
        self.assertLess(n.pos.distance_to(g.core_pos), r0 - 0.75) #반경이 줄어듦
        g.player.hp = 10 ** 9 #자폭병에 먼저 죽지 않게 (거점 도달로 지는지만 봄)
        run(g, 100)
        self.assertEqual(g.core_hp, 0)
        self.assertEqual(g.phase, "lose")

    def test_summon_suicide_no_gold(self):
        g = new_game()
        g.god = True
        g.player.pos.update(0.5, 0.5)
        g.spawn_boss("nest", g.nest_start_point(0))
        run(g, S.NEST["emerge"] + S.NEST["summon_every"] + 0.1)
        sui = [m for m in g.monsters if m.kind == "suicide"]
        self.assertEqual(len(sui), 3)
        self.assertTrue(all(m.gold == 0 for m in sui))

    def test_acid_cone(self):
        g = new_game()
        n = g.spawn_boss("nest", Vec(12, 2.5))
        n.set_mode("move")
        n.acid_cd = 0
        g.player.pos.update(n.pos + Vec(0, n.radius + 1.5)) #사거리 안
        for _ in range(int(S.ACID["warn"] / DT) + 2):
            n.update_acid(g, DT)
        self.assertEqual(g.player.hp, PLAYER_HP - S.ACID["damage"])
        #예고가 고정된 뒤 옆으로 피하면 안 맞음
        n.acid_cd = 0
        for _ in range(int((S.ACID["warn"] - 0.3) / DT)):
            n.update_acid(g, DT)
        g.player.pos.update(n.pos + Vec(n.radius + 1.5, 0))
        for _ in range(int(0.5 / DT)):
            n.update_acid(g, DT)
        self.assertEqual(g.player.hp, PLAYER_HP - S.ACID["damage"])

    def test_split_and_fuse(self):
        g = new_game()
        g.god = True
        n = g.spawn_boss("nest", Vec(12, 2.5))
        n.set_mode("move")
        n.take_damage(g, 99999)
        splits = [m for m in g.monsters if m.kind == "split"]
        self.assertEqual(len(splits), 2)
        self.assertAlmostEqual(splits[0].max_hp, S.NEST["hp"] * 0.4)
        s = splits[0]
        s.set_mode("move")
        s.take_damage(g, 99999)
        self.assertEqual(s.mode, "fuse")
        self.assertFalse(s.can_hit()) #퓨즈 중 무적
        run(g, S.SPLIT["fuse"]["time"] + 0.1)
        self.assertTrue(s.dead)
        self.assertTrue(any(e["name"] == "split_explosion" for e in g.effects))


def kill_all(g):
    for m in list(g.monsters):
        if m.can_hit():
            m.take_damage(g, 99999, Vec(1, 0))


class WaveTest(unittest.TestCase):
    #웨이브 시험
    def test_stage1_wave5_elite_squad(self):
        g = new_game(stage=1)
        g.god = True
        g.wave = 4
        g.skip_break()
        run(g, DT)
        self.assertEqual(g.wave, 5)
        self.assertEqual(g.phase, S.PHASE_WAVE)
        run(g, S.ELITES["horde"]["at"] + 0.1)
        self.assertEqual(len(g.warns), 1)
        warn_pos = Vec(g.warns[0]["pos"])
        run(g, S.WARN_TIME)
        self.assertEqual(len(g.elite_members), sum(S.ELITES["horde"]["members"].values()))
        self.assertTrue(all(m.pos.distance_to(warn_pos) < 3 for m in g.elite_members)) #예고한 자리에 뭉쳐서
        self.assertEqual(g.boss_bar()[0], S.ELITES["horde"]["name"])
        for m in g.elite_members:
            m.take_damage(g, 99999)
        run(g, DT)
        self.assertIn("격파", g.notice)

    def test_stage3_wave5_boss_warn_then_hunt(self):
        g = new_game(stage=3)
        g.god = True
        g.wave = 4
        g.skip_break()
        run(g, DT)
        self.assertEqual(g.wave, 5)
        run(g, 10.1)
        self.assertEqual(g.warns[0]["kind"], "iron")
        pos = Vec(g.warns[0]["pos"])
        run(g, S.WARN_TIME)
        boss = [m for m in g.monsters if m.kind == "iron"][0]
        self.assertLess(boss.pos.distance_to(pos), 0.25) #예고한 자리에 등장
        self.assertEqual(g.boss_bar()[0], S.IRON["name"])
        boss.take_damage(g, 99999, Vec(1, 0))
        run(g, DT)
        self.assertIn("토벌 성공", g.notice)

    def test_every_stage_win_and_bosses(self):
        #스테이지마다 5웨이브를 끝내면 승리. 보스는 1 좀비 무리, 3 철갑 파쇄자, 5 독성 둥지(+분열체)
        bosses = {1: {"elite"}, 2: set(), 3: {"iron"}, 4: set(), 5: {"nest", "split"}}
        for stage in range(1, 6):
            g = new_game(stage)
            g.god = True
            seen, boss_wave = set(), {}
            for _ in range(int(900 / DT)):
                g.skip_break()
                g.update(DT, g.player.aim, False)
                for m in g.monsters:
                    k = "elite" if m in g.elite_members else m.kind
                    if k in ("elite", "iron", "nest", "split"):
                        seen.add(k)
                        boss_wave.setdefault(k, g.wave)
                kill_all(g)
                if g.phase == "win":
                    break
            self.assertEqual(g.phase, "win", stage)
            self.assertEqual(g.wave, 5, stage)
            self.assertIn("스테이지 {} 클리어".format(stage), g.notice)
            self.assertEqual(seen, bosses[stage], stage)
            self.assertTrue(all(w == 5 for w in boss_wave.values()), (stage, boss_wave)) #보스는 5웨이브에만


if __name__ == "__main__":
    unittest.main()
