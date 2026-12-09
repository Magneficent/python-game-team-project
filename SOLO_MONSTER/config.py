# 솔로 버전 몬스터 파트 config (TEAM_PROMPT 규칙: 숫자는 모두 여기)
# 팀원 config.py와 합칠 때: '시험용 뼈대' 구역은 팀원 값을 쓰고, '몬스터' 구역만 옮겨 붙인다.
# 단위: 거리 픽셀, 시간 초, 1타일 = 40px (벽 한 칸)

# =====================================================================
# [작성: AI(Claude)] 시험용 뼈대 (팀원 config.py에 이미 있는 값. 합칠 때는 팀원 값을 씀)
# =====================================================================
WIDTH, HEIGHT = 960, 640
FPS = 60
TILE = 40 #1타일 = 벽 한 칸

BASE_RADIUS = 32
BASE_HP = 500
PLAYER_RADIUS = 14
PLAYER_HP = 110
PLAYER_SPEED = 220
BULLET_RADIUS = 4
BULLET_SPEED = 600
BULLET_DAMAGE = 12 #공격가 기준
FIRE_RATE = 8 #초당 발사 수
WALL_RADIUS = 20
WALL_HP = 80

# =====================================================================
# [작성: AI(Claude)] 몬스터 (이 아래를 팀원 config.py에 옮겨 붙임)
# =====================================================================
#몬스터 걷는 속도 배율 (아래 표의 speed에 곱함). 돌진·폭발 같은 공격 속도와 둥지 나선 속도는 그대로
MONSTER_SPEED_MUL = 0.7

# 일반 몬스터 6종. 앞의 3종(runner, chaser, tank)은 팀원 문서의 이름·값 그대로
#   target: 'base' = 거점으로 감 / 'player' = 플레이어를 쫓아감
#   dps: 목표에 닿아 있는 동안 초당 피해 (벽에 막히면 벽에도 같은 피해)
#   charge / fuse / arrive: 이 값이 있는 종류만 그 행동을 함 (돌진 / 자폭 / 도착하면 사라짐)
MONSTERS = {
    "runner": {"name": "돌격병", "radius": 12, "speed": 90, "hp": 20, "dps": 15, "target": "base", "gold": 5},
    "chaser": {"name": "추적자", "radius": 12, "speed": 120, "hp": 30, "dps": 20, "target": "player", "gold": 6},
    "tank": {"name": "거대병", "radius": 22, "speed": 50, "hp": 150, "dps": 40, "target": "base", "gold": 15},
    #돌파형: 플레이어 가까이 가면 직선 돌진, 맞은 플레이어를 밀어냄
    "breaker": {"name": "돌파병", "radius": 14, "speed": 100, "hp": 60, "dps": 20, "target": "player", "gold": 10,
                "charge": {"start": 80, #몸 가장자리 사이 거리가 이만큼 안이면 돌진 시작
                           "speed": 320, "dist": 320, #돌진 속도, 최대 거리 (8타일)
                           "damage": 25, "push": 80, #맞은 플레이어 피해, 밀려나는 거리 (2타일)
                           "cooldown": 6.0}},
    #수송형: 플레이어 무시하고 빠르게 거점으로. 거점·벽에 닿으면 큰 피해를 주고 사라짐. 죽거나 사라질 때 돌격병 5마리
    "transport": {"name": "수송병", "radius": 14, "speed": 180, "hp": 40, "dps": 0, "target": "base", "gold": 10,
                  "arrive": {"base_damage": 50, "wall_damage": 80, "spawn": "runner", "count": 5}},
    #자폭형: 플레이어 가까이 가면 2초 뒤 폭발 (그동안 절반 속도로 쫓아감). 먼저 죽이면 그 자리에서 바로 폭발
    "suicide": {"name": "자폭병", "radius": 12, "speed": 150, "hp": 20, "dps": 0, "target": "player", "gold": 6,
                "fuse": {"start": 40, "time": 2.0, "slow": 0.5, "radius": 80, #폭발 반경 2타일
                         "player_damage": 35, "monster_damage": 30, "wall_damage": 40}},
}

#철갑 파쇄자 (3웨이브 보스): 방향별 장갑, 예고 돌진, 벽에 부딪히면 기절 + 장갑판 파괴, 장갑판 0장이면 광폭화
IRON = {
    "name": "철갑 파쇄자", "radius": 40, "hp": 1200, "speed": 70, "rage_speed": 95, "dps": 30, "gold": 200,
    "detect": 320, "lose": 400, #이 거리 안의 플레이어를 쫓음, 이 거리 밖으로 나가면 놓치고 거점으로
    "charge_start": 240, #대상과의 거리(가장자리 사이)가 이만큼 안이면 멈추고 돌진 예고 (6타일)
    "warn": 2.0, "rage_warn": 1.5, "lock": 0.5, #예고 시간 (솔로 보정 값), 마지막 0.5초는 방향 고정
    "charge_speed": 360, "charge_dist": 480, "lane_width": 80, #돌진 경로 12타일, 폭 = 몸 폭
    "charge_damage": 40, "push": 80, "base_damage": 100, #거점 돌진 피해 = 거점 체력의 20%
    "cooldown": 6.0, "rage_cooldown": 3.0,
    "stun_wall": 3.0, "stun_wall_rage": 2.0, "stun_base": 3.0, "stun_edge": 1.5,
    "plates": 3,
    "front_mul": {3: 0.3, 2: 0.4, 1: 0.6, 0: 1.0}, #정면에서 맞을 때 받는 피해 비율 (남은 장갑판 수별)
    "side_mul": 0.7, #측면 (장갑판 0장이면 1.0)
    "plate_break": 84, #정면으로 받은 피해(줄이기 전)가 이만큼 쌓이면 장갑판 1장 깨짐 (기본 공격 7대)
}

#독성 둥지 (5웨이브 보스): 땅에서 솟아오름, 거점 둘레 나선 배회, 자폭병 소환, 산성 분출, 죽으면 분열체 2개
NEST = {
    "name": "독성 둥지", "radius": 52, "hp": 1500, "gold": 150,
    "emerge": 15 / 8, #등장 모션 시간 (이 동안 피격·행동 없음)
    "start_radius": 250, #거점 중심에서 이 거리에 등장해 나선을 그림
    "orbit_speed": 60, "shrink": 1.6, #나선을 도는 속도, 반경이 줄어드는 속도 (거점 도달까지 약 100초)
    "stagger": 0.5, #벽을 부수면 잠깐 멈춤
    "summon_every": 12.0, "summon_count": 3, "summon_cap": 12, "summon_kind": "suicide",
    "acid_cooldown": 7.0,
}
#산성 분출 (둥지, 분열체 공통): 2초 동안 부채꼴 범위를 보여주며 조준 (마지막 0.5초 고정) 후 피해
ACID = {"warn": 2.0, "lock": 0.5, "arc": 100, "reach": 120, "damage": 25} #arc = 전체 각도(도), reach = 몸 가장자리부터
#둥지 분열체: 둥지가 죽으면 좌우로 2개. 플레이어를 쫓으며 산성 분출, 죽으면 2초 퓨즈(무적) 뒤 폭발
SPLIT = {
    "name": "둥지 분열체", "radius": 36, "hp_ratio": 0.4, "speed": 100, "gold": 25,
    "spawn_time": 1.0, #나타나는 모션 (이 동안 움직이지 않음)
    "acid_cooldown": 6.0, "acid_offset": 2.5, #두 분열체의 분출 시작을 2.5초 어긋나게 (솔로 보정)
    "fuse": {"time": 2.0, "slow": 0.5, "radius": 100, "player_damage": 50, "monster_damage": 30, "wall_damage": 60},
}

#그리기용 효과 시간 (logic이 game.effects에 넣고 main이 그림)
EFFECT_TIME = {"death": 0.9, "boss_death": 1.0, "explosion": 0.6, "split_explosion": 0.7,
               "crater": 2.5, "plate_break": 0.75}

# =====================================================================
# 웨이브 (쉬는 시간, 웨이브별 몬스터, 무리, 보스 예고)
# =====================================================================
FIRST_BREAK, BREAK_TIME = 15.0, 20.0 #쉬는 시간 (첫 번째, 이후). N키로 바로 시작
SPAWN_EVERY = 0.7 #일반 몬스터 한 마리씩 나오는 간격
WAVES = [ #웨이브별 일반 몬스터 (팀원 문서 값 + 새 종류). elite = 무리, boss = (보스, 웨이브 시작 뒤 예고 시각)
    {"monsters": {"runner": 8}, "elite": "armor", "boss": None},
    {"monsters": {"runner": 10, "chaser": 4, "suicide": 3, "transport": 2}, "elite": None, "boss": None},
    {"monsters": {"runner": 12, "chaser": 6, "tank": 1, "breaker": 3}, "elite": None, "boss": ("iron", 10.0)},
    {"monsters": {"runner": 14, "chaser": 8, "tank": 2, "breaker": 3, "suicide": 4, "transport": 2},
     "elite": None, "boss": None},
    {"monsters": {"runner": 12, "chaser": 8, "tank": 3, "suicide": 4, "transport": 2}, "elite": None,
     "boss": ("nest", 3.0)},
]
#1인 봇 시험에서 거대병2·돌파병3·수송병2면 1웨이브에 자주 져서 줄임
ELITES = {"armor": {"name": "장갑 행렬", "members": {"tank": 1, "breaker": 2, "transport": 1}, "at": 2.0}}
WARN_TIME = 3.0 #보스·무리 예고 뒤 등장까지
BOSS_NAMES = {"iron": "철갑 파쇄자", "nest": "독성 둥지"}
