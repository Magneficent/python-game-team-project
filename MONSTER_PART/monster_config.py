# 몬스터 파트 설정값 (SOLO_MERGED/config.py의 몬스터·웨이브·공격·몸 충돌·소리 구역을 그대로 옮김)
# 팀 config.py 맨 아래에 이 한 줄을 넣으면 됨:  from monster_config import *
# 단위: 거리 = 타일, 속도 = 초당 타일, 시간 = 초 (1타일 = TILE_SIZE px)
# 팀 config.py에 이미 있어야 하는 값: TILE, MAP_W, MAP_H, BASE_CENTER, BASE_W, BASE_H, SCREEN_SIZE,
#   DRAW_ROWS, ASSETS, UI_IMAGES, PHASE_SHOP (자세한 내용은 README.md)
from config import ASSETS, BASE_W, BASE_H

# ---------- 몬스터가 쓰는 게임 값 ----------
#ai 시작
CORE_HALF = (BASE_W / 2, BASE_H / 2) #거점 판정 사각형의 절반 크기 (BASE_CENTER 기준)
#ai 끝
WALL_RADIUS = 0.5 #구조물(벽) 한 칸의 판정 반지름. 팀 구조물 크기가 다르면 맞춤
PHASE_WAVE = "wave" #웨이브 진행 중 (쉬는 시간은 팀 config의 PHASE_SHOP)

# ---------- 몬스터 ----------
#ai 시작
#몬스터 걷는 속도 배율 (아래 표의 speed에 곱함). 돌진·폭발 같은 공격 속도와 둥지 나선 속도는 그대로
MONSTER_SPEED_MUL = 0.7

# 일반 몬스터 6종. 앞의 3종(runner, chaser, tank)은 팀원 문서의 이름·값 그대로
#   target: 'core' = 거점으로 감 / 'player' = 플레이어를 쫓아감
#ai 끝
#   dps: 초당 피해. 공격 모션 한 바퀴(ATTACK every초)에 dps x every만큼을 hit_frames(타격 프레임)에 나눠서 줌 (벽도 같음)
#ai 시작
#   charge / fuse / arrive: 이 값이 있는 종류만 그 행동을 함 (돌진 / 자폭 / 도착하면 사라짐)
MONSTERS = {
    "runner": {"name": "돌격병", "radius": 0.3, "speed": 2.25, "hp": 20, "dps": 15, "target": "core", "gold": 5,
#ai 끝
               "hit_frames": (4,)}, #두 손 내려치기
    #ai 시작
    "chaser": {"name": "추적자", "radius": 0.3, "speed": 3, "hp": 30, "dps": 20, "target": "player", "gold": 6,
    #ai 끝
               "hit_frames": (3, 5)}, #할퀴기 + 물기 (한 번에 10씩)
    "tank": {"name": "거대병", "radius": 0.55, "speed": 1.25, "hp": 150, "dps": 40, "target": "core", "gold": 15,
             "hit_frames": (3,)}, #훅 펀치
    #ai 시작
    #돌파형: 플레이어 가까이 가면 직선 돌진, 맞은 플레이어를 밀어냄
    "breaker": {"name": "돌파병", "radius": 0.35, "speed": 2.5, "hp": 60, "dps": 20, "target": "player", "gold": 10,
    #ai 끝
                "hit_frames": (3,), #펀치
                "charge": {"start": 4, #몸 가장자리 사이 거리가 이만큼 안이면 멈추고 돌진 예고
                           "warn": 1.2, "lock": 0.3, #예고 시간 (준비 소리 길이), 마지막 0.3초는 방향 고정
                           #ai 시작
                           "speed": 8, "dist": 8, #돌진 속도, 최대 거리
                           "damage": 25, "push": 2, #맞은 플레이어 피해, 밀려나는 거리
                           "cooldown": 6.0}},
    #수송형: 플레이어 무시하고 빠르게 거점으로. 거점·벽에 닿으면 큰 피해를 주고 사라짐. 죽거나 사라질 때 돌격병 5마리
    "transport": {"name": "수송병", "radius": 0.35, "speed": 4.5, "hp": 40, "dps": 0, "target": "core", "gold": 10,
                  "arrive": {"core_damage": 50, "wall_damage": 80, "spawn": "runner", "count": 5}},
    #자폭형: 플레이어 가까이 가면 2초 뒤 폭발 (그동안 절반 속도로 쫓아감). 먼저 죽이면 그 자리에서 바로 폭발
    "suicide": {"name": "자폭병", "radius": 0.3, "speed": 3.75, "hp": 20, "dps": 0, "target": "player", "gold": 6,
                "fuse": {"start": 1, "time": 2.0, "slow": 0.5, "radius": 2, #폭발 반경
                         "player_damage": 35, "monster_damage": 30, "wall_damage": 40}},
}
SPAWN_GAP = 0.35 #수송병이 죽을 때 돌격병이 나오는 거리 (몸 가장자리부터)

#철갑 파쇄자 (3웨이브 보스): 방향별 장갑, 예고 돌진, 벽에 부딪히면 기절 + 장갑판 파괴, 장갑판 0장이면 광폭화
IRON = {
    "name": "철갑 파쇄자", "radius": 1, "hp": 1200, "speed": 1.75, "rage_speed": 2.375, "dps": 30, "gold": 200,
                           #ai 끝
    "hit_frames": (4,), #근접 펀치
    #ai 시작
    "detect": 8, "lose": 10, #이 거리 안의 플레이어를 쫓음, 이 거리 밖으로 나가면 놓치고 거점으로
    "charge_start": 6, #대상과의 거리(가장자리 사이)가 이만큼 안이면 멈추고 돌진 예고
    "warn": 2.0, "rage_warn": 1.5, "lock": 0.5, #예고 시간 (솔로 보정 값), 마지막 0.5초는 방향 고정
    "charge_speed": 9, "charge_dist": 12, "lane_width": 2, #돌진 경로 12타일, 폭 = 몸 폭
    "charge_damage": 40, "push": 2, "core_damage": 100, #거점 돌진 피해 (거점 체력 500 기준 20%로 정한 값)
    "cooldown": 6.0, "rage_cooldown": 3.0,
    "stun_wall": 3.0, "stun_wall_rage": 2.0, "stun_core": 3.0, "stun_edge": 1.5,
    "plates": 3,
    "front_mul": {3: 0.3, 2: 0.4, 1: 0.6, 0: 1.0}, #정면에서 맞을 때 받는 피해 비율 (남은 장갑판 수별)
    "side_mul": 0.7, #측면 (장갑판 0장이면 1.0)
    "plate_break": 84, #정면으로 받은 피해(줄이기 전)가 이만큼 쌓이면 장갑판 1장 깨짐 (기본 공격 7대)
}

#독성 둥지 (5웨이브 보스): 땅에서 솟아오름, 거점 둘레 나선 배회, 자폭병 소환, 산성 분출, 죽으면 분열체 2개
NEST = {
    "name": "독성 둥지", "radius": 1.3, "hp": 1500, "gold": 150,
    "emerge": 15 / 8, #등장 모션 시간 (이 동안 피격·행동 없음)
    "start_radius": 6.25, #거점 중심에서 이 거리에 등장해 나선을 그림
    "orbit_speed": 1.5, "shrink": 0.04, #나선을 도는 속도, 반경이 줄어드는 속도
    "stagger": 0.5, #벽을 부수면 잠깐 멈춤
    "summon_every": 12.0, "summon_count": 3, "summon_cap": 12, "summon_kind": "suicide",
    "summon_gap": 0.4, #소환한 자폭병이 나오는 거리 (몸 가장자리부터)
    "acid_cooldown": 7.0,
}
#산성 분출 (둥지, 분열체 공통): 2초 동안 부채꼴 범위를 보여주며 조준 (마지막 0.5초 고정) 후 피해
ACID = {"warn": 2.0, "lock": 0.5, "arc": 100, "reach": 3, "damage": 25} #arc = 전체 각도(도), reach = 몸 가장자리부터
#둥지 분열체: 둥지가 죽으면 좌우로 2개. 플레이어를 쫓으며 산성 분출, 죽으면 2초 퓨즈(무적) 뒤 폭발
SPLIT = {
    "name": "둥지 분열체", "radius": 0.9, "hp_ratio": 0.4, "speed": 2.5, "gold": 25,
    "spawn_time": 1.0, #나타나는 모션 (이 동안 움직이지 않음)
    "acid_cooldown": 6.0, "acid_offset": 2.5, #두 분열체의 분출 시작을 2.5초 어긋나게 (솔로 보정)
    "fuse": {"time": 2.0, "slow": 0.5, "radius": 2.5, "player_damage": 50, "monster_damage": 30, "wall_damage": 60},
}
    #ai 끝

#몬스터 스프라이트 배율 (UI가 플레이어 40x44 프레임을 60x66으로 그리는 것과 같게)
MONSTER_SPRITE_SCALE = 1.5

#ai 시작
#그리기용 효과 시간 (logic이 game.effects에 넣고 monster_draw가 그림)
EFFECT_TIME = {"death": 0.9, "boss_death": 1.0, "explosion": 0.6, "split_explosion": 0.7,
               "crater": 2.5, "plate_break": 0.75,
#ai 끝
               "nest_death": 1.3 / (5 / 8)} #둥지 사망: 갈라지는 프레임(8개 중 5)이 분열 소리의 1.3초에 오도록 (약 2.08초)

# ---------- 웨이브 (쉬는 시간, 웨이브별 몬스터, 무리, 보스 예고) ----------
FIRST_BREAK, BREAK_TIME = 15.0, 20.0 #쉬는 시간 (첫 번째, 이후). N키로 바로 시작
SPAWN_EVERY = 0.7 #일반 몬스터 한 마리씩 나오는 간격 (맵 가장자리에서)
#스테이지(UI의 라운드 선택) 5개. 스테이지 = {waves: 웨이브 5개} (스테이지별 설정은 waves 옆에 추가). 웨이브: monsters = 일반 몬스터 수, elite = 무리, boss = (보스, 웨이브 시작 뒤 예고 시각)
#각 스테이지 5웨이브가 보스 웨이브: 1스테이지 좀비 무리, 3스테이지 철갑 파쇄자, 5스테이지 독성 둥지 (2·4스테이지는 보스 없음)
#새 종류는 스테이지마다 조금씩 등장: 1 돌격병·추적자·거대병 / 2 돌파병·수송병 / 3 자폭병 (몬스터 수는 임시값)
STAGES = [
    {"waves": [ #1스테이지
         {"monsters": {"runner": 6}, "elite": None, "boss": None},
         {"monsters": {"runner": 8, "chaser": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 8, "chaser": 4}, "elite": None, "boss": None},
         {"monsters": {"runner": 10, "chaser": 4, "tank": 1}, "elite": None, "boss": None},
         {"monsters": {"runner": 8, "chaser": 4}, "elite": "horde", "boss": None},
     ]},
    {"waves": [ #2스테이지
         {"monsters": {"runner": 8, "chaser": 4}, "elite": None, "boss": None},
         {"monsters": {"runner": 8, "chaser": 4, "breaker": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 10, "chaser": 4, "transport": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 10, "chaser": 6, "tank": 1, "breaker": 2, "transport": 1}, "elite": None, "boss": None},
         {"monsters": {"runner": 12, "chaser": 6, "tank": 2, "breaker": 3, "transport": 2}, "elite": None, "boss": None},
     ]},
    {"waves": [ #3스테이지
         {"monsters": {"runner": 10, "chaser": 4, "suicide": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 10, "chaser": 6, "breaker": 2, "suicide": 3}, "elite": None, "boss": None},
         {"monsters": {"runner": 12, "chaser": 6, "tank": 1, "transport": 2, "suicide": 3}, "elite": None, "boss": None},
         {"monsters": {"runner": 12, "chaser": 6, "tank": 2, "breaker": 3, "transport": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 12, "chaser": 6, "tank": 1, "breaker": 3}, "elite": None, "boss": ("iron", 10.0)},
     ]},
    {"waves": [ #4스테이지
         {"monsters": {"runner": 12, "chaser": 6, "tank": 1, "suicide": 3}, "elite": None, "boss": None},
         {"monsters": {"runner": 12, "chaser": 8, "breaker": 3, "transport": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 14, "chaser": 8, "tank": 2, "suicide": 4, "transport": 2}, "elite": None, "boss": None},
         {"monsters": {"runner": 14, "chaser": 8, "tank": 2, "breaker": 3, "suicide": 4, "transport": 2},
          "elite": None, "boss": None},
         {"monsters": {"runner": 16, "chaser": 10, "tank": 3, "breaker": 4, "suicide": 4, "transport": 3},
          "elite": None, "boss": None},
     ]},
    {"waves": [ #5스테이지
         {"monsters": {"runner": 14, "chaser": 8, "tank": 2, "breaker": 3}, "elite": None, "boss": None},
         {"monsters": {"runner": 14, "chaser": 8, "suicide": 4, "transport": 3}, "elite": None, "boss": None},
         {"monsters": {"runner": 16, "chaser": 10, "tank": 3, "breaker": 4, "suicide": 4}, "elite": None, "boss": None},
         {"monsters": {"runner": 16, "chaser": 10, "tank": 3, "breaker": 4, "suicide": 4, "transport": 3},
          "elite": None, "boss": None},
         {"monsters": {"runner": 12, "chaser": 8, "tank": 3, "suicide": 4, "transport": 2}, "elite": None,
          "boss": ("nest", 3.0)},
     ]},
]
#1스테이지 5웨이브 보스로 옮기면서 원래 구성(거대병2·돌파병3·수송병2)으로 되돌림 (예전 1웨이브일 때는 거대병1·돌파병2·수송병1로 줄였었음)
ELITES = {"horde": {"name": "좀비 무리", "members": {"tank": 2, "breaker": 3, "transport": 2}, "at": 2.0,
                    #ai 시작
                    "radius": 1.5, "spacing": 0.85}} #radius = 예고 원 크기, spacing = 멤버 사이 간격
                    #ai 끝
WARN_TIME = 3.0 #보스·무리 예고 뒤 등장까지
BOSS_NAMES = {"iron": "철갑 파쇄자", "nest": "독성 둥지"}

# ---------- 근접 공격 모션 ----------
#닿으면 공격 모션 한 바퀴를 끝까지 휘두르고, 타격 프레임을 지나는 순간 그때 닿아 있는 대상에게만 피해 (멀어졌으면 헛스윙)
ATTACK = {
    "every": 1.0, #공격 모션 한 바퀴 (초)
    "frames": 7, #공격 시트 프레임 수 (zombies 폴더 attack, crusher_attack)
    "reach": 0.15, #타격 순간 몸 가장자리 사이가 이만큼 안이면 맞음 (몸 충돌로 살짝 떨어져도 맞게)
}

# ---------- 몸 충돌 (몬스터끼리, 몬스터와 플레이어) ----------
BODY = {
    "monster_push": 3.0, #몬스터끼리 겹쳤을 때 밀어내는 최대 속도 (타일/초). 작은 몬스터가 더 많이 밀림
    "player_push": 1.5, #일반 몬스터가 플레이어를 밀어내는 속도 (플레이어 이동 4보다 작아서 힘주면 지나감)
    "shove": 2.5, #플레이어가 걷고 있는 몬스터를 밀어내는 속도
    "slack": 0.02, #플레이어와 몬스터를 떼어 놓을 때 남겨 둘 겹침 (닿아서 공격하는 판정이 유지되게)
    "heavy": ("iron", "nest", "split"), #보스: 다른 몸에 밀리지 않고, 플레이어는 통과하지 못함
    "pushable_modes": ("move", "fuse"), #이 상태인 일반 몬스터만 밀림 (공격·돌진 예고·돌진 중에는 버팀)
}

# ---------- 몬스터 소리 (monster_sound.py) ----------
#ai 시작
MONSTER_SOUNDS = ASSETS / "sounds" / "sfx" / "monster"
MONSTER_SOUND = {
    "volume": 0.5, #몬스터 효과음 기본 음량 (UI 효과음은 SOUND_VOLUME)
    "near": 8, "far": 18, #플레이어에서 near타일 안은 최대 음량, far타일 밖은 안 들림 (사이는 점점 작게)
    "repeat_gap": 0.06, #같은 파일을 이 초 안에 다시 재생하지 않음 (총알 연사로 피격음이 겹치지 않게)
#ai 끝
    "attack_every": ATTACK["every"], #공격 모션 한 바퀴 길이 (공격음 간격)
    #ai 시작
    "attack_gap": 0.3, #같은 종류 공격음끼리 최소 간격 (여러 마리가 동시에 때릴 때 너무 시끄럽지 않게)
    "groan_every": (4.0, 9.0), #몬스터마다 이 범위의 무작위 초마다 신음
    "groan_gap": 0.8, #신음끼리 최소 간격 (여러 마리가 한꺼번에 신음하지 않게)
    "channels": 32, #동시에 재생할 수 있는 소리 수 (pygame 기본 8)
}
    #ai 끝
