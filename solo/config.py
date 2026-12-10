#게임 설정 값, 데이터 모음
from pathlib import Path


# =====================================================================
# 1. 기본 실행 설정 - UI 테스트·스토리 켜기, 창 제목, 버전, FPS, 기본 캐릭터
# =====================================================================
ui_test = True
story = True
ending_story = True

# 게임 창의 제목을 지정합니다.
TITLE = "PEW PEW"
GAME_VERSION = "0.1"
FPS = 60  # 초당 최대 화면 갱신 횟수
PLAYER_ID = 1
DEFAULT_CHARACTER = "assault"

# =====================================================================
# 2. 화면·맵 크기 - 타일 = 맵 한 칸 (TILE_SIZE px)
# =====================================================================
SCREEN_SIZE = (1280, 720)
UI_SIZE = SCREEN_SIZE
MAP_W = 50
MAP_H = 50

# 타일 하나의 픽셀 크기에 사용할 값을 정합니다.
TILE_SIZE = 50

# 예전 코드 호환용 이름 (TILE_SIZE와 같은 값)
TILE = TILE_SIZE
MAP_PIXEL_SIZE = (MAP_W * TILE_SIZE, MAP_H * TILE_SIZE)
MAP_ART_SCALE = (MAP_W * TILE_SIZE / 3840, MAP_H * TILE_SIZE / 2240)

# =====================================================================
# 3. 파일 경로 - 실행 위치와 무관하게 solo/assets 폴더를 씀
# =====================================================================
# 실행 위치와 무관하게 solo 폴더의 리소스를 사용합니다.
ASSETS = Path(__file__).resolve().parent / "assets"
UI_IMAGES = ASSETS / "images"
UI_SOUNDS = ASSETS / "sounds" / "ui"

# 배경음 파일을 읽을 폴더를 지정합니다.
MUSIC_SOUNDS = ASSETS / "sounds" / "music"
UI_FONTS = ASSETS / "fonts"

# =====================================================================
# 4. 사용자 설정 기본값
# =====================================================================
PREFERENCE_DEFAULTS = {"master_volume": 100, "effects_volume": 100, "music_volume": 60,
                       "muted": False, "fullscreen": False}

# =====================================================================
# 5. 색
# =====================================================================
# 색 (R, G, B)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (120, 120, 120)
RED = (220, 60, 60)
BLUE = (60, 120, 220)

# HUD, 카드와 상점에서 공통으로 쓰는 색과 표시 설정입니다.
INK = (233, 237, 229)
MUTED = (170, 181, 175)
OLIVE = (187, 202, 139)

# 골드(돈) 표시 색
GOLD = (231, 177, 102)
COIN_ICON = "common/coin_icon"

# =====================================================================
# 6. 버튼·화면 전환 애니메이션
# =====================================================================
# 확대·눌림·복귀 배율, 애니메이션 길이(초), 원본 효과음 음량
BUTTON_HOVER = 1.05
BUTTON_PRESSED = 0.97
BUTTON_REBOUND = 1.08
BUTTON_DURATION = 0.15
SOUND_VOLUME = 0.42

# 페이드 시작 전 버튼 복귀 구간과 페이드 길이(초)
FADE_DELAY = 0.09
FADE_OUT = 0.2
FADE_IN = 0.3
ILLUSTRATION_FADE = 0.26

# =====================================================================
# 7. 거점·헬기·상인 - BASE_CENTER는 타일 좌표, *_POSITION은 픽셀 좌표
# =====================================================================
BASE_W = 3
BASE_H = 3
BASE_CENTER = (25, 25)
BASE_HITBOX = (BASE_W * TILE_SIZE, BASE_H * TILE_SIZE)
CORE_HP = 800 #거점(헬기 착륙장) 체력
CORE_HALF = (BASE_W / 2, BASE_H / 2) #거점 판정 사각형의 절반 크기 (BASE_CENTER 기준)
HELICOPTER_Y_OFFSET = -24
HELIPAD_POSITION = (BASE_CENTER[0] * TILE_SIZE, BASE_CENTER[1] * TILE_SIZE)
HELICOPTER_LANDING = (HELIPAD_POSITION[0], HELIPAD_POSITION[1] + HELICOPTER_Y_OFFSET)
HELI_LANDING_TIME = 3.0
HELI_DEPART_TIME = 1.8
MERCHANT_OFFSET = (2.5, 2.0)

MERCHANT_POSITION = (HELIPAD_POSITION[0] + round(MERCHANT_OFFSET[0] * TILE_SIZE),
                     HELIPAD_POSITION[1] + round(MERCHANT_OFFSET[1] * TILE_SIZE))
MERCHANT_INTERACTION_DISTANCE = 96

# =====================================================================
# 8. 플레이어·캐릭터
# =====================================================================
PLAYER_RADIUS = 0.35
PLAYER_FEET_OFFSET = 20
PLAYER_FEET_Y = PLAYER_FEET_OFFSET

CHARACTERS = {'assault': {'name': '공격가',
             'hp': 110,
             'skills': ['swap'],
             'weapons': ['ar', 'shotgun'],
             'build_enable': False},
 'engineer': {'name': '건축가', 'hp': 85, 'skills': ['repair'], 'weapons': ['pistol'], 'build_enable': True},
 'scout': {'name': '정찰가', 'hp': 95, 'skills': ['dash'], 'weapons': ['dmr'], 'build_enable': False},
 'tanker': {'name': '탱커', 'hp': 220, 'skills': [], 'weapons': ['smg'], 'build_enable': False}}

# 캐릭터 선택 카드의 이름, 역할과 설명입니다.
CHARACTER_MENU = (
    # 선택 화면에 보여줄 직업 이름과 설명을 묶습니다.
    ("assault", CHARACTERS["assault"]["name"], "ASSAULT", "화력 특화",
     "무기 2개 사용", "총기 두 개를 장비하고, 전투 상황에 맞춰 바꿔 사용할 수 있습니다.",
     "높은 공격력으로 몰려오는 좀비를 빠르게 제압하는 화력 특화 캐릭터입니다. 건축물을 설치할 수 없습니다."),
    ("engineer", CHARACTERS["engineer"]["name"], "ENGINEER", "방어 시설 구축 및 유지",
     "거점 수리", "좀비의 공격으로 손상된 거점을 수리할 수 있습니다.",
     "체력과 공격력은 낮지만, 방어시설을 빠르게 배치하고 거점을 유지하는 데 강한 지원형 캐릭터입니다."),
    ("scout", CHARACTERS["scout"]["name"], "SCOUT", "탐색 및 원거리 전투",
     "넓은 시야와 대시", "기본 시야가 넓으며, 대시로 빠르게 위치를 바꿀 수 있습니다.",
     "이동 속도가 빠르고 시야가 넓어 주변을 살피기 좋습니다. 적과 거리를 유지하며 원거리에서 싸우는 데 강합니다."),
    ("tanker", CHARACTERS["tanker"]["name"], "TANK", "방어 및 생존",
     "방어막 부여", "방어막을 부여해 받는 피해를 막습니다.",
     "받는 피해가 적고 생존력이 높아, 좀비가 몰려올 때 앞에서 버티며 보호하는 데 강합니다."),
)
CHARACTER_PREVIEW_SKILL = {"assault": "swap", "engineer": "repair", "scout": "dash", "tanker": "shield"}
BASIC_SKILL_ICON_ORDER = ("grenade", "swap", "mine", "repair", "dash", "snipe", "shield", "taunt")
#[AI: Claude] 시작
# HUD 스킬 칸에 적을 키 (없는 스킬은 칸 순서대로 Q, E)
SKILL_KEYS = {"swap": "1/2", "dash": "Q", "repair": "E",
              "grenade": "Q", "master": "Q", "boom": "C", "chargeshot": "우클릭",
              "invinc": "3", "doubleup": "3", "def_base": "3"}
# 액티브 증강: 고르면 HUD 스킬 칸에 나옴. 값 = 쿨타임 키 (player에 저장, None이면 쿨타임 없음)
ACTIVE_AUGMENTS = {"grenade": "grenade_cd", "master": "mine_cd", "boom": "boom_cd", "chargeshot": None,
                   "invinc": "aug_cd", "doubleup": "aug_cd", "def_base": "aug_cd"}
#[AI] 끝

# =====================================================================
# 9. 게임 진행 상태·라운드 - 단계(phase), 부채꼴 공격 상태 이름, 시작 골드
# =====================================================================
PHASE_PREPARE = "prepare"
PHASE_SHOP = "shop"
PHASE_WAVE = "wave" #웨이브 진행 중 (쉬는 시간은 PHASE_SHOP)
ROUND_COUNT = 5
START_GOLD = 50
CONE_WARN = "warn"
CONE_LOCK = "lock"
CONE_FIRE = "fire"

# =====================================================================
# 10. 웨이브 - 쉬는 시간, 웨이브별 몬스터, 무리, 보스 예고
# =====================================================================
#[AI: Claude] 시작
# [합침] MONSTER_PART/monster_config.py 내용을 그대로 옮김 (몬스터 담당이 그 파일을 고치면 여기도 같이 맞출 것)
#[AI] 끝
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
                    #[AI: ChatGPT] 시작
                    "radius": 1.5, "spacing": 0.85}} #radius = 예고 원 크기, spacing = 멤버 사이 간격
                    #[AI] 끝
WARN_TIME = 3.0 #보스·무리 예고 뒤 등장까지
BOSS_NAMES = {"iron": "철갑 파쇄자", "nest": "독성 둥지"}

# =====================================================================
# 11. 상점·증강
# =====================================================================
#상점 구매 아이템 종류
SHOP = [
    {"name": "회복약", "price": 50, "event": "heal", "amount": 25},
    {"name": "체력 증가", "price": 100, "event": "hp_up", "amount": 10},
    {"name": "이동속도 증가", "price": 100, "event": "speed_up", "amount": 0.3}
]

#증강 종류
AGUMENTS = [
    {"name": "grenade", "character": "assault", "content": "Q키로 광역 딜을 넣습니다."},
    {"name": "akimbo", "character": "assault", "content": "무기 2개를 동시에 사용합니다."},
    {"name": "vampire", "character": "assault", "content": "입힌 피해의 0.2%만큼 체력을 회복합니다."},
    {"name": "burst", "character": "assault", "content": "무기를 바꾸면 5초간 데미지가 2배로 증가합니다."},
    {"name": "shield", "character": "tanker", "content": "본인에게 방어막을 부여합니다."},
    {"name": "giant", "character": "tanker", "content": "최대 체력의 2%만큼 공격력이 증가합니다"},
    {"name": "reflex", "character": "tanker", "content": "입힌 피해의 0.5%를 가까운 적에게 돌려줍니다."},
    {"name": "invinc", "character": "tanker", "content": "3키를 눌러 5초간 무적상태가 됩니다."},
    {"name": "chargeshot", "character": "scout", "content": "우클릭으로 차징시 적을 관통합니다."},
    {"name": "avoid", "character": "scout", "content": "일정 확률로 피격을 무시합니다."},
    {"name": "doubleup", "character": "scout", "content": "3키를 눌러 5초간 이동속도가 2배 증가합니다."},
    {"name": "knockback", "character": "scout", "content": "공격을 받은 적이 밀려납니다."},
    {"name": "master", "character": "engineer", "content": "Q키로 지뢰를 설치합니다."},
    {"name": "boom", "character": "engineer", "content": "배치된 모든 지뢰를 폭파시키고, 주변에 데미지를 넣습니다."},
    {"name": "healdrone", "character": "engineer", "content": "거점을 자동 수리하는 드론을 배치합니다."},
    {"name": "def_base", "character": "engineer", "content": "3 키를 눌러 5초간 거점이 무적상태가 됩니다."},
]
#[AI: Claude] 시작
# 증강 카드에 그릴 아이콘 (assets/images 기준 경로, 증강 이름 → 아이콘)
AUGMENT_ICONS = {
    "grenade": "augment/icons/grenade", "akimbo": "augment/icons/akimbo",
    "vampire": "augment/icons/lifesteal", "burst": "augment/icons/double_damage",
    "shield": "augment/icons/guardian_shield", "giant": "augment/icons/strong_body",
    "reflex": "augment/icons/damage_reflection", "invinc": "augment/icons/invincibility",
    "chargeshot": "augment/icons/charge_shot", "avoid": "augment/icons/dodge",
    "doubleup": "augment/icons/strider", "knockback": "augment/icons/knockback",
    "master": "augment/icons/building_expansion", "boom": "augment/icons/base_explosion",
    "healdrone": "augment/icons/repair_drone", "def_base": "augment/icons/base_protection",
}
AUGMENT_CARD_COUNT = 3       # 한 번에 보여 줄 증강 카드 수

AUGMENT_SKILL_KEY_TIME = 5.0 # 3키 증강 스킬(invinc·def_base·doubleup) 유지 시간(초)
AUGMENT_SKILL_COOLDOWN = 20  # 3키 증강 스킬 쿨타임(초)
GRENADE = {"damage": 60, "radius": 2, "range": 4, "cooldown": 8}  # grenade(Q): 조준 방향 range타일 앞에서 폭발
SHIELD_MAX = 60              # shield: 방어막 최대치 (피해를 체력보다 먼저 받음)
SHIELD_REGEN = 5             # shield: 초당 방어막 회복량
GIANT_RATE = 0.02            # giant: 최대 체력 × 이 값만큼 총알 피해 증가
REFLEX_RATE = 0.5            # reflex: 받은 피해 × 이 값을 가장 가까운 적에게
AVOID_CHANCE = 0.2           # avoid: 피격을 무시할 확률
KNOCKBACK = 0.3              # knockback: 총알에 맞은 몬스터가 밀리는 거리(타일)
HEALDRONE_HEAL = 3           # healdrone: 거점 초당
MINE = {"max": 3, "cooldown": 5, "trigger": 0.4, "radius": 2, "damage": 80}  # master(Q): 지뢰. trigger = 밟았다고 보는 반지름
CHARGE_TIME = 1.0            # chargeshot: 우클릭을 이만큼(초) 누르고 떼면 관통탄
CHARGE_MUL = 2               # chargeshot: 관통탄 피해 배율
BOOM = {"radius": 2, "damage": 100, "cooltime": 15}
VAMPIRE_RATE = 0.2
BURST_TIME = 5.0
#[AI] 끝

# =====================================================================
# 12. 총알·무기 - BULLET_*는 팀 값(픽셀), MONSTER_BULLET_*는 몬스터 파트 값(타일)
# =====================================================================
#총알
BULLET_SPEED = 500 #탄속
BULLET_LIFE = 3.0 #총알 사거리(수명:초)
BULLET_RADIUS = 1.5 #총알 크기

MONSTER_BULLET_RADIUS = 0.1

MONSTER_BULLET_SPEED = 15 #초당 타일
BULLET_DAMAGE = 12 #공격가 기준
FIRE_RATE = 8 #초당 발사 수

#총
WEAPONS = {
    "smg": {"rapid": 500, "dmg": 7, "reload": 1.5, "ammo": 20},
    "pistol":        {"rapid": 300, "dmg": 9, "reload": 1,   "ammo": 11},
    "shotgun":       {"rapid": 250, "dmg": 11, "reload": 2.5, "ammo": 7},
    "ar":            {"rapid": 450, "dmg": 8, "reload": 2,   "ammo": 30},
    "dmr":           {"rapid": 150, "dmg": 20, "reload": 2.5, "ammo": 10},
}

# =====================================================================
# 13. 벽
# =====================================================================
WALL_RADIUS = 0.5 #벽 한 칸 (판정은 원)
WALL_HP = 80
#[AI: Claude] 시작
WALL_COST = 2  # 벽 하나에 드는 돌 (G키)
#[AI] 끝

# =====================================================================
# 14. 몬스터 - 단위: 거리 = 타일, 속도 = 초당 타일, 시간 = 초 (1타일 = TILE_SIZE px)
# =====================================================================
#[AI: Claude] 시작
# [합침] MONSTER_PART/monster_config.py 내용을 그대로 옮김 (몬스터 담당이 그 파일을 고치면 여기도 같이 맞출 것)
#[AI] 끝
#[AI: Claude] 시작
# 몬스터 그림 시트의 방향별 줄 번호 (monster_draw가 씀, SOLO_MERGED config와 같은 값)
DRAW_ROWS = {"down": 0, "up": 1, "left": 2, "right": 3}
#[AI] 끝

# ---------- 몬스터 ----------
#[AI: ChatGPT] 시작
#몬스터 걷는 속도 배율 (아래 표의 speed에 곱함). 돌진·폭발 같은 공격 속도와 둥지 나선 속도는 그대로
MONSTER_SPEED_MUL = 0.7

# 일반 몬스터 6종. 앞의 3종(runner, chaser, tank)은 팀원 문서의 이름·값 그대로
#   target: 'core' = 거점으로 감 / 'player' = 플레이어를 쫓아감
#[AI] 끝
#   dps: 초당 피해. 공격 모션 한 바퀴(ATTACK every초)에 dps x every만큼을 hit_frames(타격 프레임)에 나눠서 줌 (벽도 같음)
#[AI: ChatGPT] 시작
#   charge / fuse / arrive: 이 값이 있는 종류만 그 행동을 함 (돌진 / 자폭 / 도착하면 사라짐)
MONSTERS = {
    "runner": {"name": "돌격병", "radius": 0.3, "speed": 2.25, "hp": 20, "dps": 15, "target": "core", "gold": 5,
#[AI] 끝
               "hit_frames": (4,)}, #두 손 내려치기
    #[AI: ChatGPT] 시작
    "chaser": {"name": "추적자", "radius": 0.3, "speed": 3, "hp": 30, "dps": 20, "target": "player", "gold": 6,
    #[AI] 끝
               "hit_frames": (3, 5)}, #할퀴기 + 물기 (한 번에 10씩)
    "tank": {"name": "거대병", "radius": 0.55, "speed": 1.25, "hp": 150, "dps": 40, "target": "core", "gold": 15,
             "hit_frames": (3,)}, #훅 펀치
    #[AI: ChatGPT] 시작
    #돌파형: 플레이어 가까이 가면 직선 돌진, 맞은 플레이어를 밀어냄
    "breaker": {"name": "돌파병", "radius": 0.35, "speed": 2.5, "hp": 60, "dps": 20, "target": "player", "gold": 10,
    #[AI] 끝
                "hit_frames": (3,), #펀치
                "charge": {"start": 4, #몸 가장자리 사이 거리가 이만큼 안이면 멈추고 돌진 예고
                           "warn": 1.2, "lock": 0.3, #예고 시간 (준비 소리 길이), 마지막 0.3초는 방향 고정
                           #[AI: ChatGPT] 시작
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
                           #[AI] 끝
    "hit_frames": (4,), #근접 펀치
    #[AI: ChatGPT] 시작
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
    #[AI] 끝

#몬스터 스프라이트 배율 (UI가 플레이어 40x44 프레임을 60x66으로 그리는 것과 같게)
MONSTER_SPRITE_SCALE = 1.5

#[AI: ChatGPT] 시작
#그리기용 효과 시간 (logic이 game.effects에 넣고 monster_draw가 그림)
EFFECT_TIME = {"death": 0.9, "boss_death": 1.0, "explosion": 0.6, "split_explosion": 0.7,
               "crater": 2.5, "plate_break": 0.75,
#[AI] 끝
               "nest_death": 1.3 / (5 / 8)} #둥지 사망: 갈라지는 프레임(8개 중 5)이 분열 소리의 1.3초에 오도록 (약 2.08초)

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
#[AI: ChatGPT] 시작
MONSTER_SOUNDS = ASSETS / "sounds" / "sfx" / "monster"
MONSTER_SOUND = {
    "volume": 0.5, #몬스터 효과음 기본 음량 (UI 효과음은 SOUND_VOLUME)
    "near": 8, "far": 18, #플레이어에서 near타일 안은 최대 음량, far타일 밖은 안 들림 (사이는 점점 작게)
    "repeat_gap": 0.06, #같은 파일을 이 초 안에 다시 재생하지 않음 (총알 연사로 피격음이 겹치지 않게)
#[AI] 끝
    "attack_every": ATTACK["every"], #공격 모션 한 바퀴 길이 (공격음 간격)
    #[AI: ChatGPT] 시작
    "attack_gap": 0.3, #같은 종류 공격음끼리 최소 간격 (여러 마리가 동시에 때릴 때 너무 시끄럽지 않게)
    "groan_every": (4.0, 9.0), #몬스터마다 이 범위의 무작위 초마다 신음
    "groan_gap": 0.8, #신음끼리 최소 간격 (여러 마리가 한꺼번에 신음하지 않게)
    "channels": 32, #동시에 재생할 수 있는 소리 수 (pygame 기본 8)
}
    #[AI] 끝

# =====================================================================
# 15. 맵 장식
# =====================================================================
STONE_SPRITES = ("game/props/rock_small", "game/props/rock_pile")
STONE_SIZES = ((30, 30), (43, 43))

# 맵 장식 이미지와 배치 좌표입니다.
MAP_PROPS = {
  "types": {
    "rock_large": {"image": "props/rock_large.png"},
    "dry_tree": {"image": "props/dry_tree.png"},
    "dead_tree": {"image": "props/dead_tree.png"},
    "grass": {"image": "props/grass.png"},
    "weeds": {"image": "props/weeds.png"},
    "bush": {"image": "props/bush.png"},
    "ground_crack": {"image": "props/ground_crack.png"},
    "gravel": {"image": "props/gravel.png"},
    "concrete_debris": {"image": "props/concrete_debris.png"},
    "metal_scrap": {"image": "props/metal_scrap.png"}
  },
  "placements": [
    {"type": "ground_crack", "offset": [-1565, -1598], "size": [111, 111], "angle": 0},
    {"type": "ground_crack", "offset": [246, -1495], "size": [121, 121], "flip": True, "angle": -9},
    {"type": "gravel", "offset": [151, -1470], "size": [75, 75], "flip": True, "angle": -9},
    {"type": "gravel", "offset": [1425, -1438], "size": [86, 86], "angle": -18},
    {"type": "gravel", "offset": [-763, -1430], "size": [72, 72], "angle": 15},
    {"type": "gravel", "offset": [-46, -1421], "size": [61, 61], "angle": -9},
    {"type": "ground_crack", "offset": [240, -1445], "size": [131, 131], "flip": True, "angle": 8},
    {"type": "ground_crack", "offset": [-470, -1366], "size": [67, 67], "angle": -9},
    {"type": "gravel", "offset": [850, -1347], "size": [78, 78], "angle": 15},
    {"type": "gravel", "offset": [1005, -1341], "size": [66, 66], "angle": -9},
    {"type": "ground_crack", "offset": [1001, -1330], "size": [95, 95], "flip": True, "angle": 15},
    {"type": "gravel", "offset": [-610, -1303], "size": [42, 42], "angle": -18},
    {"type": "ground_crack", "offset": [1444, -1335], "size": [113, 113], "angle": -18},
    {"type": "ground_crack", "offset": [1092, -1342], "size": [135, 135], "flip": True, "angle": -18},
    {"type": "gravel", "offset": [-1406, -1283], "size": [91, 91], "flip": True, "angle": -9},
    {"type": "gravel", "offset": [-1375, -1263], "size": [61, 61], "angle": 15},
    {"type": "gravel", "offset": [837, -1265], "size": [71, 71], "angle": 15},
    {"type": "ground_crack", "offset": [-1280, -1256], "size": [101, 101], "flip": True, "angle": -18},
    {"type": "gravel", "offset": [1769, -1208], "size": [95, 95], "angle": -18},
    {"type": "ground_crack", "offset": [1597, -1189], "size": [106, 106], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [863, -1194], "size": [123, 123], "angle": 8},
    {"type": "gravel", "offset": [1789, -1140], "size": [54, 54], "angle": -9},
    {"type": "gravel", "offset": [1711, -1116], "size": [37, 37], "angle": 15},
    {"type": "ground_crack", "offset": [-284, -1143], "size": [102, 102], "angle": -9},
    {"type": "gravel", "offset": [-422, -897], "size": [37, 37], "flip": True, "angle": 8},
    {"type": "gravel", "offset": [-1584, -861], "size": [51, 51], "angle": 8},
    {"type": "gravel", "offset": [1218, -841], "size": [82, 82], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [-2040, -820], "size": [75, 75], "flip": True, "angle": 0},
    {"type": "gravel", "offset": [-881, -809], "size": [57, 57], "angle": 0},
    {"type": "gravel", "offset": [1251, -786], "size": [41, 41], "angle": 8},
    {"type": "ground_crack", "offset": [-1034, -822], "size": [130, 130], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [2076, -811], "size": [122, 122], "angle": 15},
    {"type": "gravel", "offset": [668, -763], "size": [75, 75], "angle": -9},
    {"type": "gravel", "offset": [785, -623], "size": [53, 53], "angle": 8},
    {"type": "ground_crack", "offset": [625, -624], "size": [94, 94], "angle": 8},
    {"type": "gravel", "offset": [751, -541], "size": [67, 67], "angle": 15},
    {"type": "gravel", "offset": [812, -552], "size": [97, 97], "angle": 8},
    {"type": "ground_crack", "offset": [716, -560], "size": [125, 125], "angle": 0},
    {"type": "ground_crack", "offset": [746, -523], "size": [110, 110], "angle": 15},
    {"type": "gravel", "offset": [-1161, -436], "size": [38, 38], "angle": -9},
    {"type": "gravel", "offset": [1031, -434], "size": [47, 47], "angle": 0},
    {"type": "gravel", "offset": [-1570, -433], "size": [96, 96], "angle": -18},
    {"type": "gravel", "offset": [-1022, -388], "size": [75, 75], "angle": 8},
    {"type": "gravel", "offset": [-1583, -357], "size": [39, 39], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [1542, -374], "size": [89, 89], "flip": True, "angle": 8},
    {"type": "gravel", "offset": [-1140, -347], "size": [80, 80], "angle": 0},
    {"type": "ground_crack", "offset": [1518, -315], "size": [97, 97], "flip": True, "angle": 8},
    {"type": "ground_crack", "offset": [960, -318], "size": [134, 134], "flip": True, "angle": 8},
    {"type": "gravel", "offset": [1847, -227], "size": [57, 57], "angle": -9},
    {"type": "ground_crack", "offset": [1979, -197], "size": [126, 126], "flip": True, "angle": 8},
    {"type": "ground_crack", "offset": [1850, -192], "size": [121, 121], "flip": True, "angle": 8},
    {"type": "gravel", "offset": [1438, -129], "size": [62, 62], "flip": True, "angle": 0},
    {"type": "gravel", "offset": [-73, -52], "size": [70, 41], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [-74, 36], "size": [100, 62], "flip": True, "angle": 0},
    {"type": "gravel", "offset": [-1768, 129], "size": [56, 56], "flip": True, "angle": 15},
    {"type": "ground_crack", "offset": [-799, 207], "size": [120, 120], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [-58, 375], "size": [128, 128], "angle": -9},
    {"type": "ground_crack", "offset": [1480, 485], "size": [67, 67], "flip": True, "angle": -18},
    {"type": "ground_crack", "offset": [-1571, 520], "size": [63, 63], "angle": -9},
    {"type": "ground_crack", "offset": [-1499, 539], "size": [59, 59], "angle": 0},
    {"type": "gravel", "offset": [-1684, 574], "size": [61, 61], "flip": True, "angle": -18},
    {"type": "ground_crack", "offset": [-833, 567], "size": [92, 92], "angle": 15},
    {"type": "ground_crack", "offset": [-1846, 553], "size": [135, 135], "flip": True, "angle": 15},
    {"type": "gravel", "offset": [-781, 630], "size": [97, 97], "angle": -18},
    {"type": "gravel", "offset": [-1691, 665], "size": [85, 85], "flip": True, "angle": -9},
    {"type": "gravel", "offset": [580, 678], "size": [79, 79], "flip": True, "angle": -18},
    {"type": "ground_crack", "offset": [1307, 704], "size": [94, 94], "flip": True, "angle": -18},
    {"type": "gravel", "offset": [-695, 799], "size": [71, 71], "flip": True, "angle": 0},
    {"type": "gravel", "offset": [-606, 821], "size": [73, 73], "flip": True, "angle": 15},
    {"type": "gravel", "offset": [-1384, 830], "size": [82, 82], "flip": True, "angle": 15},
    {"type": "gravel", "offset": [1859, 847], "size": [84, 84], "angle": -18},
    {"type": "ground_crack", "offset": [1449, 824], "size": [136, 136], "angle": -18},
    {"type": "ground_crack", "offset": [-219, 864], "size": [80, 80], "angle": 8},
    {"type": "gravel", "offset": [1537, 880], "size": [66, 66], "angle": 8},
    {"type": "gravel", "offset": [659, 920], "size": [43, 43], "angle": -9},
    {"type": "ground_crack", "offset": [-163, 892], "size": [136, 136], "flip": True, "angle": -18},
    {"type": "ground_crack", "offset": [741, 955], "size": [68, 68], "angle": -18},
    {"type": "ground_crack", "offset": [-309, 1032], "size": [124, 124], "flip": True, "angle": -18},
    {"type": "ground_crack", "offset": [-221, 1108], "size": [98, 98], "flip": True, "angle": 0},
    {"type": "gravel", "offset": [-1762, 1188], "size": [55, 55], "angle": -9},
    {"type": "gravel", "offset": [790, 1187], "size": [74, 74], "flip": True, "angle": -18},
    {"type": "gravel", "offset": [-1556, 1217], "size": [56, 56], "angle": -18},
    {"type": "ground_crack", "offset": [-1686, 1197], "size": [106, 106], "angle": -9},
    {"type": "ground_crack", "offset": [726, 1217], "size": [76, 76], "angle": 8},
    {"type": "gravel", "offset": [711, 1227], "size": [89, 89], "flip": True, "angle": -18},
    {"type": "ground_crack", "offset": [739, 1245], "size": [76, 76], "flip": True, "angle": -18},
    {"type": "gravel", "offset": [1711, 1265], "size": [54, 54], "flip": True, "angle": -9},
    {"type": "ground_crack", "offset": [-1700, 1320], "size": [87, 87], "flip": True, "angle": 15},
    {"type": "ground_crack", "offset": [1726, 1301], "size": [136, 136], "angle": 15},
    {"type": "gravel", "offset": [1687, 1415], "size": [100, 100], "flip": True, "angle": 0},
    {"type": "concrete_debris", "offset": [-250, -1645], "size": [109, 109], "flip": True},
    {"type": "grass", "offset": [-400, -1593], "size": [43, 43], "flip": True, "angle": 8},
    {"type": "dry_tree", "offset": [-762, -1529], "size": [82, 82], "angle": -9},
    {"type": "weeds", "offset": [1513, -1488], "size": [21, 21], "angle": -9},
    {"type": "metal_scrap", "offset": [-931, -1504], "size": [52, 52], "flip": True, "angle": -18},
    {"type": "bush", "offset": [-850, -1450], "size": [36, 36], "flip": True, "angle": 15},
    {"type": "metal_scrap", "offset": [1453, -1432], "size": [34, 34], "angle": 0},
    {"type": "metal_scrap", "offset": [1527, -1426], "size": [54, 54], "flip": True, "angle": 15},
    {"type": "metal_scrap", "offset": [-474, -1416], "size": [61, 61], "flip": True, "angle": -9},
    {"type": "dry_tree", "offset": [1007, -1405], "size": [67, 67], "flip": True, "angle": 8},
    {"type": "dry_tree", "offset": [1019, -1393], "size": [56, 56], "angle": 8},
    {"type": "weeds", "offset": [-959, -1374], "size": [40, 40], "angle": 0},
    {"type": "metal_scrap", "offset": [-603, -1378], "size": [48, 48], "angle": -9},
    {"type": "dead_tree", "offset": [-541, -1389], "size": [121, 121], "flip": True},
    {"type": "weeds", "offset": [836, -1338], "size": [27, 27], "angle": -9},
    {"type": "bush", "offset": [1505, -1342], "size": [34, 34], "angle": -9},
    {"type": "grass", "offset": [1098, -1346], "size": [44, 44], "flip": True, "angle": 0},
    {"type": "metal_scrap", "offset": [1504, -1336], "size": [38, 38], "angle": 15},
    {"type": "dry_tree", "offset": [-478, -1354], "size": [76, 76], "angle": 15},
    {"type": "grass", "offset": [-1037, -1320], "size": [40, 40], "angle": -18},
    {"type": "bush", "offset": [894, -1301], "size": [50, 50], "angle": 15},
    {"type": "bush", "offset": [-946, -1269], "size": [56, 56], "flip": True, "angle": -18},
    {"type": "metal_scrap", "offset": [893, -1262], "size": [56, 56], "flip": True, "angle": -9},
    {"type": "dry_tree", "offset": [931, -1269], "size": [83, 83], "angle": 0},
    {"type": "metal_scrap", "offset": [-1397, -1256], "size": [58, 58], "flip": True, "angle": 8},
    {"type": "grass", "offset": [-1426, -1236], "size": [21, 21], "flip": True, "angle": 0},
    {"type": "concrete_debris", "offset": [947, -1259], "size": [81, 81]},
    {"type": "metal_scrap", "offset": [717, -1240], "size": [47, 47], "flip": True, "angle": -18},
    {"type": "dry_tree", "offset": [969, -1229], "size": [57, 57], "flip": True, "angle": -18},
    {"type": "dry_tree", "offset": [995, -1209], "size": [53, 53], "angle": 0},
    {"type": "metal_scrap", "offset": [251, -1153], "size": [42, 42], "flip": True, "angle": -9},
    {"type": "weeds", "offset": [1593, -1142], "size": [21, 21], "angle": 8},
    {"type": "grass", "offset": [296, -1155], "size": [49, 49], "angle": -9},
    {"type": "dry_tree", "offset": [-373, -1155], "size": [55, 55], "angle": -18},
    {"type": "bush", "offset": [993, -1148], "size": [58, 58], "angle": 15},
    {"type": "grass", "offset": [1032, -1124], "size": [29, 29], "angle": 0},
    {"type": "bush", "offset": [1799, -1124], "size": [36, 36], "angle": -9},
    {"type": "dry_tree", "offset": [251, -1144], "size": [80, 80], "flip": True, "angle": 8},
    {"type": "grass", "offset": [1035, -1122], "size": [44, 44], "angle": -9},
    {"type": "dry_tree", "offset": [1785, -1131], "size": [67, 67], "flip": True, "angle": -9},
    {"type": "bush", "offset": [216, -1096], "size": [50, 50], "angle": 8},
    {"type": "grass", "offset": [94, -1074], "size": [45, 45], "flip": True, "angle": -9},
    {"type": "grass", "offset": [82, -1021], "size": [34, 34], "angle": -18},
    {"type": "weeds", "offset": [222, -1014], "size": [30, 30], "angle": -9},
    {"type": "metal_scrap", "offset": [1780, -1016], "size": [49, 49], "flip": True, "angle": -18},
    {"type": "bush", "offset": [-2087, -968], "size": [42, 42], "flip": True, "angle": 15},
    {"type": "weeds", "offset": [-1607, -936], "size": [33, 33], "angle": -9},
    {"type": "metal_scrap", "offset": [19, -937], "size": [41, 41], "flip": True, "angle": 0},
    {"type": "dry_tree", "offset": [-254, -941], "size": [55, 55], "angle": -18},
    {"type": "dry_tree", "offset": [-343, -939], "size": [54, 54], "angle": 15},
    {"type": "metal_scrap", "offset": [-304, -929], "size": [46, 46], "flip": True, "angle": 15},
    {"type": "dry_tree", "offset": [140, -936], "size": [81, 81], "flip": True, "angle": -18},
    {"type": "dry_tree", "offset": [-1697, -920], "size": [64, 64], "angle": -18},
    {"type": "metal_scrap", "offset": [-491, -882], "size": [31, 31], "angle": -18},
    {"type": "metal_scrap", "offset": [-1163, -887], "size": [58, 58], "flip": True, "angle": 0},
    {"type": "dry_tree", "offset": [-235, -872], "size": [65, 65], "angle": 0},
    {"type": "metal_scrap", "offset": [-454, -858], "size": [53, 53], "flip": True, "angle": -18},
    {"type": "weeds", "offset": [802, -835], "size": [39, 39], "angle": 8},
    {"type": "grass", "offset": [839, -829], "size": [37, 37], "angle": 15},
    {"type": "concrete_debris", "offset": [-910, -856], "size": [97, 97]},
    {"type": "grass", "offset": [-1125, -819], "size": [26, 26], "angle": 15},
    {"type": "weeds", "offset": [1255, -813], "size": [29, 29], "angle": -18},
    {"type": "weeds", "offset": [726, -809], "size": [39, 39], "flip": True, "angle": -18},
    {"type": "grass", "offset": [-1190, -809], "size": [40, 40], "angle": -18},
    {"type": "bush", "offset": [-338, -791], "size": [40, 40], "angle": -18},
    {"type": "metal_scrap", "offset": [-2102, -785], "size": [34, 34], "flip": True, "angle": 8},
    {"type": "grass", "offset": [1131, -787], "size": [38, 38], "angle": 0},
    {"type": "grass", "offset": [1165, -769], "size": [43, 43], "angle": -18},
    {"type": "weeds", "offset": [741, -752], "size": [24, 24], "angle": 15},
    {"type": "dead_tree", "offset": [2083, -787], "size": [103, 103]},
    {"type": "dry_tree", "offset": [697, -747], "size": [53, 53], "flip": True, "angle": 0},
    {"type": "weeds", "offset": [1406, -724], "size": [21, 21], "angle": 15},
    {"type": "concrete_debris", "offset": [-238, -719], "size": [97, 97], "flip": True},
    {"type": "metal_scrap", "offset": [-224, -674], "size": [36, 36], "angle": -18},
    {"type": "dry_tree", "offset": [-297, -680], "size": [58, 58], "angle": 15},
    {"type": "weeds", "offset": [-272, -667], "size": [41, 41], "flip": True, "angle": -18},
    {"type": "metal_scrap", "offset": [-274, -648], "size": [37, 37], "angle": 15},
    {"type": "concrete_debris", "offset": [815, -585], "size": [74, 74]},
    {"type": "grass", "offset": [811, -536], "size": [29, 29], "angle": 8},
    {"type": "metal_scrap", "offset": [-1145, -487], "size": [35, 35], "angle": 0},
    {"type": "dry_tree", "offset": [1792, -478], "size": [54, 54], "angle": -18},
    {"type": "dry_tree", "offset": [1448, -479], "size": [60, 60], "angle": 8},
    {"type": "bush", "offset": [1477, -462], "size": [42, 42], "flip": True, "angle": 0},
    {"type": "weeds", "offset": [-1675, -456], "size": [34, 34], "flip": True, "angle": 0},
    {"type": "bush", "offset": [1633, -450], "size": [52, 52], "angle": 15},
    {"type": "grass", "offset": [1008, -429], "size": [34, 34], "flip": True, "angle": -9},
    {"type": "grass", "offset": [1547, -413], "size": [28, 28], "angle": -18},
    {"type": "dry_tree", "offset": [-1489, -423], "size": [79, 79], "flip": True, "angle": -9},
    {"type": "weeds", "offset": [-1080, -396], "size": [30, 30], "flip": True, "angle": 15},
    {"type": "weeds", "offset": [-1148, -385], "size": [39, 39], "flip": True, "angle": 15},
    {"type": "dry_tree", "offset": [908, -361], "size": [58, 58], "angle": 15},
    {"type": "concrete_debris", "offset": [-1022, -375], "size": [111, 111], "flip": True},
    {"type": "dead_tree", "offset": [1805, -374], "size": [109, 109]},
    {"type": "bush", "offset": [1866, -329], "size": [39, 39], "flip": True, "angle": 0},
    {"type": "weeds", "offset": [1514, -324], "size": [32, 32], "flip": True, "angle": 8},
    {"type": "weeds", "offset": [-1481, -301], "size": [35, 35], "angle": -18},
    {"type": "weeds", "offset": [1601, -194], "size": [21, 21], "angle": -18},
    {"type": "dry_tree", "offset": [1990, -206], "size": [74, 74], "flip": True, "angle": 8},
    {"type": "bush", "offset": [217, -110], "size": [56, 46], "angle": 8},
    {"type": "bush", "offset": [1471, -80], "size": [35, 35], "flip": True, "angle": 8},
    {"type": "dead_tree", "offset": [302, -127], "size": [94, 130], "flip": True},
    {"type": "weeds", "offset": [-212, 18], "size": [33, 42], "angle": 0},
    {"type": "rock_large", "offset": [-178, 10], "size": [92, 78], "flip": True},
    {"type": "dry_tree", "offset": [-303, 53], "size": [64, 82], "flip": True, "angle": 15},
    {"type": "grass", "offset": [-121, 90], "size": [42, 37], "flip": True, "angle": -18},
    {"type": "metal_scrap", "offset": [260, 115], "size": [49, 33], "flip": True, "angle": 15},
    {"type": "metal_scrap", "offset": [-695, 125], "size": [57, 57], "flip": True, "angle": -18},
    {"type": "grass", "offset": [-899, 156], "size": [28, 28], "angle": -18},
    {"type": "bush", "offset": [-762, 174], "size": [51, 51], "flip": True, "angle": 8},
    {"type": "dry_tree", "offset": [-672, 169], "size": [77, 77], "flip": True, "angle": 8},
    {"type": "bush", "offset": [1326, 220], "size": [35, 35], "angle": 8},
    {"type": "metal_scrap", "offset": [1233, 220], "size": [40, 40], "angle": 0},
    {"type": "metal_scrap", "offset": [1675, 235], "size": [48, 48], "flip": True, "angle": 0},
    {"type": "grass", "offset": [1550, 240], "size": [46, 46], "angle": 0},
    {"type": "concrete_debris", "offset": [-92, 258], "size": [110, 86]},
    {"type": "metal_scrap", "offset": [1567, 295], "size": [40, 40], "flip": True, "angle": 15},
    {"type": "bush", "offset": [1686, 303], "size": [38, 38], "flip": True, "angle": -9},
    {"type": "rock_large", "offset": [1291, 289], "size": [80, 80]},
    {"type": "weeds", "offset": [1304, 321], "size": [36, 36], "flip": True, "angle": 15},
    {"type": "metal_scrap", "offset": [1573, 340], "size": [52, 52], "angle": 8},
    {"type": "metal_scrap", "offset": [1307, 364], "size": [53, 53], "flip": True, "angle": 0},
    {"type": "dead_tree", "offset": [-335, 367], "size": [107, 107], "flip": True},
    {"type": "weeds", "offset": [-361, 472], "size": [37, 37], "angle": 8},
    {"type": "metal_scrap", "offset": [1457, 473], "size": [48, 48], "flip": True, "angle": -9},
    {"type": "metal_scrap", "offset": [-326, 470], "size": [62, 62], "angle": -9},
    {"type": "bush", "offset": [-372, 485], "size": [37, 37], "flip": True, "angle": 8},
    {"type": "weeds", "offset": [-1588, 506], "size": [30, 30], "flip": True, "angle": 0},
    {"type": "grass", "offset": [466, 588], "size": [40, 40], "flip": True, "angle": 0},
    {"type": "grass", "offset": [-1657, 593], "size": [37, 37], "flip": True, "angle": -18},
    {"type": "bush", "offset": [1328, 689], "size": [37, 37], "flip": True, "angle": -18},
    {"type": "dry_tree", "offset": [-1761, 671], "size": [80, 80], "flip": True, "angle": -18},
    {"type": "concrete_debris", "offset": [1452, 737], "size": [80, 80]},
    {"type": "dry_tree", "offset": [1280, 744], "size": [80, 80], "angle": 8},
    {"type": "grass", "offset": [-685, 777], "size": [21, 21], "angle": 0},
    {"type": "weeds", "offset": [-176, 788], "size": [28, 28], "angle": 15},
    {"type": "metal_scrap", "offset": [1306, 793], "size": [40, 40], "angle": -18},
    {"type": "bush", "offset": [1898, 826], "size": [37, 37], "angle": 15},
    {"type": "weeds", "offset": [-1738, 836], "size": [26, 26], "flip": True, "angle": -18},
    {"type": "bush", "offset": [-685, 840], "size": [38, 38], "flip": True, "angle": -18},
    {"type": "grass", "offset": [-282, 864], "size": [21, 21], "angle": -9},
    {"type": "dry_tree", "offset": [1269, 840], "size": [71, 71], "angle": 8},
    {"type": "metal_scrap", "offset": [-212, 858], "size": [54, 54], "angle": 8},
    {"type": "grass", "offset": [-642, 877], "size": [48, 48], "flip": True, "angle": -9},
    {"type": "grass", "offset": [686, 897], "size": [24, 24], "angle": -9},
    {"type": "metal_scrap", "offset": [1838, 882], "size": [56, 56], "angle": 8},
    {"type": "weeds", "offset": [-1505, 896], "size": [36, 36], "angle": 15},
    {"type": "dry_tree", "offset": [1874, 893], "size": [61, 61], "flip": True, "angle": -9},
    {"type": "grass", "offset": [-736, 911], "size": [37, 37], "flip": True, "angle": 15},
    {"type": "rock_large", "offset": [1250, 902], "size": [77, 77], "flip": True},
    {"type": "weeds", "offset": [-1741, 937], "size": [22, 22], "angle": 8},
    {"type": "rock_large", "offset": [1825, 949], "size": [102, 102]},
    {"type": "dry_tree", "offset": [1325, 976], "size": [73, 73], "flip": True, "angle": -9},
    {"type": "dry_tree", "offset": [674, 1061], "size": [68, 68], "angle": 15},
    {"type": "grass", "offset": [2097, 1091], "size": [32, 32], "angle": -9},
    {"type": "bush", "offset": [707, 1117], "size": [35, 35], "angle": 8},
    {"type": "dry_tree", "offset": [643, 1125], "size": [60, 60], "flip": True, "angle": 0},
    {"type": "dry_tree", "offset": [639, 1141], "size": [57, 57], "flip": True, "angle": 15},
    {"type": "weeds", "offset": [-987, 1179], "size": [36, 36], "flip": True, "angle": 8},
    {"type": "grass", "offset": [819, 1191], "size": [28, 28], "angle": 15},
    {"type": "metal_scrap", "offset": [845, 1190], "size": [52, 52], "flip": True, "angle": -18},
    {"type": "dead_tree", "offset": [-597, 1159], "size": [125, 125]},
    {"type": "grass", "offset": [-1001, 1201], "size": [46, 46], "angle": 8},
    {"type": "metal_scrap", "offset": [-1503, 1235], "size": [55, 55], "flip": True, "angle": -18},
    {"type": "weeds", "offset": [-1111, 1257], "size": [21, 21], "flip": True, "angle": 15},
    {"type": "dry_tree", "offset": [835, 1238], "size": [66, 66], "flip": True, "angle": 15},
    {"type": "dry_tree", "offset": [1707, 1241], "size": [61, 61], "angle": -18},
    {"type": "bush", "offset": [830, 1257], "size": [47, 47], "angle": 8},
    {"type": "weeds", "offset": [841, 1267], "size": [28, 28], "flip": True, "angle": 0},
    {"type": "dead_tree", "offset": [-949, 1288], "size": [106, 106], "flip": True},
    {"type": "metal_scrap", "offset": [-202, 1330], "size": [40, 40], "flip": True, "angle": -18},
    {"type": "dead_tree", "offset": [704, 1334], "size": [110, 110]},
    {"type": "dry_tree", "offset": [-520, -236], "size": [91, 106], "angle": 8},
    {"type": "bush", "offset": [-473, -213], "size": [54, 43], "flip": True},
    {"type": "grass", "offset": [-483, -159], "size": [43, 38], "angle": -9},
    {"type": "dry_tree", "offset": [-271, -296], "size": [74, 90], "flip": True},
    {"type": "weeds", "offset": [-44, -258], "size": [34, 33], "flip": True},
    {"type": "dry_tree", "offset": [133, -285], "size": [86, 103], "angle": -7},
    {"type": "bush", "offset": [181, -247], "size": [58, 50], "angle": 9},
    {"type": "dry_tree", "offset": [529, -154], "size": [98, 110], "flip": True},
    {"type": "grass", "offset": [481, -119], "size": [39, 38], "angle": 13},
    {"type": "bush", "offset": [501, 48], "size": [47, 44], "flip": True},
    {"type": "dry_tree", "offset": [-535, 133], "size": [77, 97], "flip": True},
    {"type": "bush", "offset": [-407, 233], "size": [59, 49], "angle": 8},
    {"type": "weeds", "offset": [-329, 288], "size": [40, 37]},
    {"type": "dry_tree", "offset": [468, 251], "size": [102, 119], "angle": 9},
    {"type": "grass", "offset": [547, 240], "size": [37, 37], "angle": -8},
    {"type": "bush", "offset": [91, 251], "size": [52, 46], "flip": True},
    {"type": "dry_tree", "offset": [-1070, 472], "size": [94, 109], "angle": -6},
    {"type": "bush", "offset": [-1020, 514], "size": [60, 53]},
    {"type": "dry_tree", "offset": [1060, 574], "size": [87, 107], "flip": True},
    {"type": "bush", "offset": [1115, 613], "size": [56, 47], "angle": 8},
    {"type": "dry_tree", "offset": [447, -1042], "size": [99, 116], "angle": 6},
    {"type": "dry_tree", "offset": [-1726, -185], "size": [103, 103], "flip": True, "angle": 0},
    {"type": "dry_tree", "offset": [-621, -830], "size": [74, 74], "flip": True, "angle": -6},
    {"type": "dry_tree", "offset": [-1422, 105], "size": [87, 87], "flip": False, "angle": -12},
    {"type": "dry_tree", "offset": [60, 332], "size": [75, 75], "flip": False, "angle": 0},
    {"type": "dry_tree", "offset": [-157, 955], "size": [74, 74], "flip": True, "angle": -12},
    {"type": "dry_tree", "offset": [-671, 958], "size": [81, 81], "flip": False, "angle": 12},
    {"type": "dry_tree", "offset": [-83, 316], "size": [102, 102], "flip": False, "angle": 12},
    {"type": "dry_tree", "offset": [846, 517], "size": [102, 102], "flip": False, "angle": -6},
    {"type": "dry_tree", "offset": [-1184, -954], "size": [72, 72], "flip": True, "angle": -12},
    {"type": "dry_tree", "offset": [-908, -1030], "size": [75, 75], "flip": False, "angle": -12},
    {"type": "dry_tree", "offset": [-1103, 648], "size": [89, 89], "flip": False, "angle": -12},
    {"type": "dry_tree", "offset": [1743, -962], "size": [93, 93], "flip": False, "angle": 6},
    {"type": "dry_tree", "offset": [-484, 271], "size": [99, 99], "flip": True, "angle": -6},
    {"type": "dry_tree", "offset": [436, -39], "size": [80, 80], "flip": False, "angle": -12},
    {"type": "dry_tree", "offset": [-1109, -282], "size": [105, 105], "flip": False, "angle": -12},
    {"type": "dry_tree", "offset": [1072, -697], "size": [72, 72], "flip": True, "angle": -6},
    {"type": "dead_tree", "offset": [1235, -524], "size": [95, 95], "flip": True, "angle": 0},
    {"type": "dead_tree", "offset": [1428, 634], "size": [106, 106], "flip": False, "angle": 12},
    {"type": "dead_tree", "offset": [-1123, -163], "size": [90, 90], "flip": False, "angle": 12},
    {"type": "dead_tree", "offset": [-963, -127], "size": [95, 95], "flip": True, "angle": 12},
    {"type": "dead_tree", "offset": [-1215, 1015], "size": [90, 90], "flip": False, "angle": 12},
    {"type": "dead_tree", "offset": [-131, -896], "size": [92, 92], "flip": False, "angle": 6},
    {"type": "dead_tree", "offset": [975, -18], "size": [111, 111], "flip": False, "angle": 12},
    {"type": "dead_tree", "offset": [1181, 987], "size": [92, 92], "flip": True, "angle": 12},
    {"type": "dead_tree", "offset": [1510, -636], "size": [90, 90], "flip": False, "angle": 0},
    {"type": "dead_tree", "offset": [-1405, 930], "size": [120, 120], "flip": False, "angle": 6},
    {"type": "dead_tree", "offset": [974, 278], "size": [112, 112], "flip": True, "angle": -6},
    {"type": "dead_tree", "offset": [-1490, -213], "size": [95, 95], "flip": False, "angle": 12},
    {"type": "rock_large", "offset": [1438, 92], "size": [68, 68], "flip": True, "angle": 12},
    {"type": "rock_large", "offset": [1160, 513], "size": [69, 69], "flip": False, "angle": 6},
    {"type": "rock_large", "offset": [-160, -214], "size": [65, 65], "flip": True, "angle": 0},
    {"type": "rock_large", "offset": [206, 495], "size": [70, 70], "flip": False, "angle": -6},
    {"type": "rock_large", "offset": [-1058, 155], "size": [66, 66], "flip": True, "angle": 12},
    {"type": "rock_large", "offset": [-1604, 91], "size": [96, 96], "flip": False, "angle": 6},
    {"type": "rock_large", "offset": [-1628, 914], "size": [93, 93], "flip": True, "angle": -6},
    {"type": "rock_large", "offset": [659, 492], "size": [98, 98], "flip": False, "angle": -12},
    {"type": "rock_large", "offset": [-1378, -454], "size": [96, 96], "flip": True, "angle": 6},
    {"type": "rock_large", "offset": [-1756, 423], "size": [82, 82], "flip": False, "angle": 6},
    {"type": "rock_large", "offset": [-659, -673], "size": [84, 84], "flip": False, "angle": 6},
    {"type": "rock_large", "offset": [-1393, -1025], "size": [97, 97], "flip": False, "angle": 6},
    {"type": "concrete_debris", "offset": [-977, 972], "size": [62, 62], "flip": False, "angle": 12},
    {"type": "concrete_debris", "offset": [-1720, -644], "size": [64, 64], "flip": True, "angle": -12},
    {"type": "concrete_debris", "offset": [-790, -363], "size": [96, 96], "flip": False, "angle": 6},
    {"type": "concrete_debris", "offset": [1596, -42], "size": [62, 62], "flip": True, "angle": 0},
    {"type": "concrete_debris", "offset": [-88, 1036], "size": [78, 78], "flip": False, "angle": 12},
    {"type": "concrete_debris", "offset": [-468, -59], "size": [82, 82], "flip": True, "angle": -12},
    {"type": "concrete_debris", "offset": [-876, 980], "size": [85, 85], "flip": False, "angle": 0},
    {"type": "concrete_debris", "offset": [261, 877], "size": [60, 60], "flip": True, "angle": -12},
    {"type": "concrete_debris", "offset": [-644, 562], "size": [62, 62], "flip": False, "angle": -12},
    {"type": "concrete_debris", "offset": [69, -442], "size": [80, 80], "flip": True, "angle": 0},
    {"type": "metal_scrap", "offset": [-220, 575], "size": [34, 34], "flip": True, "angle": 0},
    {"type": "metal_scrap", "offset": [-799, 808], "size": [58, 58], "flip": False, "angle": 6},
    {"type": "metal_scrap", "offset": [-1163, 33], "size": [41, 41], "flip": False, "angle": -6},
    {"type": "metal_scrap", "offset": [-688, -51], "size": [32, 32], "flip": False, "angle": 6},
    {"type": "metal_scrap", "offset": [20, 684], "size": [57, 57], "flip": False, "angle": 6},
    {"type": "metal_scrap", "offset": [-1622, -15], "size": [40, 40], "flip": True, "angle": 6},
    {"type": "metal_scrap", "offset": [825, -30], "size": [52, 52], "flip": False, "angle": -6},
    {"type": "metal_scrap", "offset": [1134, 221], "size": [39, 39], "flip": False, "angle": -12},
    {"type": "bush", "offset": [1375, -1023], "size": [38, 38], "flip": False, "angle": 0},
    {"type": "bush", "offset": [-1442, 1047], "size": [34, 34], "flip": False, "angle": -12},
    {"type": "bush", "offset": [-392, -709], "size": [35, 35], "flip": True, "angle": -6},
    {"type": "bush", "offset": [-309, 595], "size": [34, 34], "flip": True, "angle": 6},
    {"type": "bush", "offset": [-1183, 133], "size": [50, 50], "flip": False, "angle": -6},
    {"type": "bush", "offset": [-829, -516], "size": [41, 41], "flip": False, "angle": 0},
    {"type": "bush", "offset": [-1329, -164], "size": [54, 54], "flip": True, "angle": -6},
    {"type": "bush", "offset": [-613, -444], "size": [49, 49], "flip": False, "angle": -6},
    {"type": "bush", "offset": [556, 370], "size": [56, 56], "flip": False, "angle": -6},
    {"type": "bush", "offset": [313, 299], "size": [46, 46], "flip": True, "angle": 12},
    {"type": "bush", "offset": [598, -689], "size": [36, 36], "flip": False, "angle": -12},
    {"type": "bush", "offset": [-998, -696], "size": [51, 51], "flip": True, "angle": -12},
    {"type": "bush", "offset": [-1802, -779], "size": [52, 52], "flip": True, "angle": 12},
    {"type": "bush", "offset": [135, -811], "size": [39, 39], "flip": True, "angle": -6},
    {"type": "bush", "offset": [-327, -391], "size": [50, 50], "flip": False, "angle": 0},
    {"type": "bush", "offset": [-515, 9], "size": [47, 47], "flip": True, "angle": 6},
    {"type": "bush", "offset": [1728, 452], "size": [48, 48], "flip": False, "angle": -6},
    {"type": "bush", "offset": [-664, -277], "size": [54, 54], "flip": True, "angle": -12},
    {"type": "bush", "offset": [1301, 68], "size": [35, 35], "flip": True, "angle": 6},
    {"type": "bush", "offset": [-1095, 914], "size": [41, 41], "flip": False, "angle": 6},
    {"type": "grass", "offset": [739, -418], "size": [46, 46], "flip": False, "angle": -6},
    {"type": "grass", "offset": [730, 247], "size": [47, 47], "flip": True, "angle": -12},
    {"type": "grass", "offset": [1025, -246], "size": [44, 44], "flip": False, "angle": -12},
    {"type": "grass", "offset": [1273, -685], "size": [39, 39], "flip": False, "angle": 6},
    {"type": "grass", "offset": [553, 1040], "size": [33, 33], "flip": False, "angle": -12},
    {"type": "grass", "offset": [962, 625], "size": [42, 42], "flip": False, "angle": 0},
    {"type": "grass", "offset": [1519, -1], "size": [34, 34], "flip": False, "angle": 6},
    {"type": "grass", "offset": [270, 609], "size": [39, 39], "flip": False, "angle": 0},
    {"type": "grass", "offset": [1000, 406], "size": [29, 29], "flip": True, "angle": -12},
    {"type": "grass", "offset": [-1296, 370], "size": [30, 30], "flip": True, "angle": -12},
    {"type": "grass", "offset": [708, -895], "size": [25, 25], "flip": True, "angle": 0},
    {"type": "grass", "offset": [1054, 137], "size": [36, 36], "flip": False, "angle": 0},
    {"type": "grass", "offset": [335, -50], "size": [34, 34], "flip": False, "angle": -6},
    {"type": "grass", "offset": [48, 482], "size": [33, 33], "flip": False, "angle": 0},
    {"type": "grass", "offset": [-1733, 181], "size": [32, 32], "flip": True, "angle": 0},
    {"type": "grass", "offset": [-1668, 1051], "size": [29, 29], "flip": False, "angle": 6},
    {"type": "weeds", "offset": [-310, -159], "size": [29, 29], "flip": True, "angle": 6},
    {"type": "weeds", "offset": [-614, 379], "size": [20, 20], "flip": False, "angle": -12},
    {"type": "weeds", "offset": [68, -363], "size": [36, 36], "flip": True, "angle": 12},
    {"type": "weeds", "offset": [625, -134], "size": [29, 29], "flip": False, "angle": 12},
    {"type": "weeds", "offset": [1597, -756], "size": [24, 24], "flip": False, "angle": -6},
    {"type": "weeds", "offset": [574, -289], "size": [18, 18], "flip": False, "angle": -12},
    {"type": "weeds", "offset": [1141, 704], "size": [25, 25], "flip": False, "angle": -12},
    {"type": "weeds", "offset": [-1465, 459], "size": [35, 35], "flip": False, "angle": 0},
    {"type": "weeds", "offset": [312, 553], "size": [27, 27], "flip": False, "angle": -12},
    {"type": "weeds", "offset": [318, -990], "size": [21, 21], "flip": False, "angle": -12},
    {"type": "weeds", "offset": [945, 868], "size": [28, 28], "flip": False, "angle": 12},
    {"type": "weeds", "offset": [26, 772], "size": [32, 32], "flip": True, "angle": 6},
    {"type": "gravel", "offset": [226, 196], "size": [52, 52], "flip": True, "angle": 12},
    {"type": "gravel", "offset": [197, 651], "size": [63, 63], "flip": False, "angle": 6},
    {"type": "gravel", "offset": [347, -217], "size": [42, 42], "flip": False, "angle": -6},
    {"type": "gravel", "offset": [-516, -458], "size": [48, 48], "flip": False, "angle": 12},
    {"type": "gravel", "offset": [1369, -917], "size": [57, 57], "flip": True, "angle": 6},
    {"type": "gravel", "offset": [-445, -610], "size": [48, 48], "flip": True, "angle": 6},
    {"type": "gravel", "offset": [229, -917], "size": [52, 52], "flip": False, "angle": 12},
    {"type": "gravel", "offset": [567, 588], "size": [63, 63], "flip": True, "angle": -6},
    {"type": "ground_crack", "offset": [1132, -50], "size": [75, 75], "flip": True, "angle": -6},
    {"type": "ground_crack", "offset": [-1301, 254], "size": [73, 73], "flip": False, "angle": -6},
    {"type": "ground_crack", "offset": [-1398, -620], "size": [67, 67], "flip": True, "angle": -6},
    {"type": "ground_crack", "offset": [1313, -302], "size": [91, 91], "flip": True, "angle": -12},
    {"type": "ground_crack", "offset": [-170, -430], "size": [70, 70], "flip": True, "angle": -6},
    {"type": "ground_crack", "offset": [731, 629], "size": [79, 79], "flip": False, "angle": 6}
  ]
}

# =====================================================================
# 16. UI 화면 배치
# =====================================================================
UI_LAYOUT = {

    "story": {
        "intro_pause_seconds": 3.0,
        #[AI: ChatGPT] 시작
        "ending_success_seconds": 2.0,
        "ending_pause_seconds": 3.0,
        #[AI] 끝
        "gradient_height": 330,
        "subtitle_x": 72,
        "subtitle_y": 478,
        "subtitle_width": 1136,
        "font_size": 23,
        "line_spacing": 30,
        "title_pos": (72, 427),
        "title_size": 28,
        "counter_pos": (72, 671),
        "counter_size": 18,
        "next": (820, 646, 168, 47),
        "skip": (1004, 646, 208, 47),
        "characters_per_second": 26,
        "fade_seconds": 0.4,
    },

    "modal": {
        "duration": 0.18,       # 열림/닫힘 애니메이션 시간(초)
        "start_scale": 0.94,
        "opacity": 180,
    },

    # 메인 메뉴
    "main_menu": {
        "logo": [352, 126, 576, 176],
        "button": [465, 334, 350, 54],  # 첫 번째 버튼
        "spacing": 66,
        "version_pos": [64, 681],
        "version_size": 14,
    },

    # 캐릭터 선택
    "character_select": {
        "card": [70, 560, 267, 60],
        "spacing": 291,
        "info": [64, 36, 410, 504],
        "frame_inset": 30,
        "back": [64, 643, 168, 45],
        "start": [1002, 643, 214, 45],
        # 확정한 직업 표시: 다음 버튼의 왼쪽을 기준으로 배치
        "badge_width": 320,
        "badge_gap": 20,
        "badge_icon": [12, -16, 32, 32],  # x는 패널 왼쪽, y는 중앙 기준
        "badge_text_x": 53,
        "badge_text_size": 20,
        # 왼쪽 설명 패널 내부: 모두 패널의 왼쪽 위 기준
        "name_y": 78,
        "name_x": 87,
        "name_size": 46,
        "emblem_x": 25,
        "emblem_size": 52,
        "emblem_y_offset": 4,
        "skill_icon_pos": [25, 120],
        "skill_title_pos": [73, 138],
        "skill_title_size": 21,
        "text_margin": 25,
        "skill_text_y": 172,
        "body_text_size": 18,
        "line_spacing": 29,
        "divider_y": 194,
        "traits_title_gap": 22,
        "traits_text_gap": 60,
    },

    # 라운드 선택
    "round_select": {
        "panel": [76, 103, 1128, 502],
        "slot": [133, 270, 194, 210],
        "spacing": 205,
        "back": [177, 515, 194, 49],
        "start": [909, 515, 194, 49],
        "title_y": 63,  # 패널 상단 기준
        "title_size": 41,
        "character_y": 111,
        "character_size": 18,
        "divider_y": 139,
        "divider_width": 960,
        "slot_title_y": 34,
        "slot_title_size": 14,
        "slot_number_y": 69,
        "slot_number_size": 37,
        "slot_icon_size": [34, 34],
        "slot_icon_y": 17,  # 슬롯 중앙 기준
        "slot_label_bottom": 38,
        "slot_label_size": 16,
    },

    # 일시정지: 실제 표시 크기로 관리(기존 세 버튼 배치 계산 결과)
    "pause": {
        "panel": [412, 172, 456, 377],
        "button": [470, 288, 340, 50],
        "spacing": 65,
        "title": "일시정지",
        "title_y": 76,  # 패널 상단 기준
        "title_size": 34,
        "panel_image": "pause/pause_panel",
    },

    # 설정: 메인 메뉴와 일시정지에서 같은 패널을 사용
    "settings": {
        "panel": [368, 92, 544, 530],
        "title": "설정",
        "title_y": 76,
        "title_size": 34,
        "panel_image": "pause/pause_panel",
        "master_volume": [430, 226, 420, 27],
        "effects_volume": [430, 281, 420, 27],
        "music_volume": [430, 336, 420, 27],
        "mute": [430, 384, 420, 42],
        "display": [430, 439, 420, 42],
        "back": [525, 524, 230, 45],
        "label_offset": -22,   # 슬라이더 상단 기준 글자 위치
        "label_size": 19,
        "track_height": 10,
        "fill_inset": 4,      # 채움 이미지의 전체 축소량
        "thumb_size": [18, 24],
        "status_y": 499,
        "status_size": 17,
    },

    # 상점
    "shop": {
        "panel": [100, 85, 1080, 550],
        "portrait": [832, 155, 320, 450],
        "slot": [130, 165, 676, 44],
        "spacing": 49,
        "slot_count": 6,
        "close": [1104, 107, 48, 36],
        "buy": [581, 539, 211, 44],
        "divider": [130, 461, 676, 2],
        "details_panel": [130, 470, 676, 135],
        "tabs": {"ability": [257, 115, 120, 36]},
        "background_inset": [48, 44],
        "portrait_inset": [24, 20],
        "title_pos": [32, 29],  # 상점 패널 왼쪽 위 기준
        "title_size": 29,
    },

    # 게임 HUD
    "hud": {
        "health_panel": [195, 628, 776, 84],
        # 원본 gameplay_panel PNG(1000 x 112)의 내부 좌표입니다.
        # 다음 다섯 항목만 [왼쪽, 위, 오른쪽, 아래] 형식입니다.
        "health": [283, 32, 975, 49],
        "experience": [248, 68, 975, 86],
        "character_icon": [35, 28, 95, 88],
        "character_name": [113, 30, 216, 54],
        "level": [116, 68, 184, 92],
        "character_name_size": 16,
        "dead_name_size": 14,
        "level_size": 14,
        "money": [1028, 14, 232, 52],
        "money_icon": [13, -16, 32, 32],  # x는 왼쪽, y는 중앙 기준
        "money_label_x": 48,
        "money_label_size": 17,
        "money_text_y": -2,
        "money_amount_right": 37,  # 오른쪽에서 안쪽으로
        "money_amount_size": 24,
        "money_amount_min_size": 10,
        "money_text_gap": 8,
        "round": [485, 14, 310, 52],
        "round_divider_ratio": 0.43,
        "round_text_size": 19,
        "time_text_size": 21,
        "boss_size": [420, 66],
        "boss_gap": 8,
        "boss_name_y": 25,
        "boss_name_size": 19,
        "boss_gauge_y": 44,
        "boss_gauge_size": [332, 10],
        "boss_hp_size": 11,
        "skills": [[992, 648, 64, 64], [1060, 648, 64, 64],
                   [1128, 648, 64, 64], [1196, 648, 64, 64]],
        "skill_icon_inset": 14,
        "skill_icon_y": -1,
        "skill_key_pos": [6, 4],
        "skill_key_size": 13,
        "stone": [1120, 586, 140, 50],
        "stone_icon": [12, -19, 38, 38],
        "stone_text_x": 60,
        "stone_text_size": 26,
    },

    # 증강 선택
    "augment": {
        "panel": [73, 59, 1134, 598],
        "title": [447, 79, 386, 78],
        "title_plate_size": [324, 78],
        "title_plate_y": 40,  # title 상단 기준
        "title_size": 31,
        "close_right": 72,
        "close_top": 24,
        "close_size": [48, 36],
        "divider_margin": 51,
        "divider_gap": 6,
        "card": [120, 178, 326, 396],
        "spacing": 357,
        "card_count": 3,
    },

    # 미션 성공/실패 화면
    "result": {
        "banner_size": [624, 208],
        "notice_gap": 14,
        "notice_size": 17,
        "overlay_opacity": 170,
    }
}

# 기존 코드에서 사용하던 이름도 같은 값을 참조하도록 유지합니다.
# 위치를 수정할 때는 위 UI_LAYOUT만 수정하면 됩니다.
SELECT_INFO = tuple(UI_LAYOUT["character_select"]["info"])
SELECT_FRAME_INSET = UI_LAYOUT["character_select"]["frame_inset"]
SELECT_BACK = tuple(UI_LAYOUT["character_select"]["back"])
SELECT_START = tuple(UI_LAYOUT["character_select"]["start"])

# =====================================================================
# 17. UI 미리보기용 샘플 값
# =====================================================================
# main.py 게임 화면이 쓰는 값이라 다시 넣음 (없으면 게임 화면 진입 시 AttributeError)
PREVIEW_GOLD = 10
PREVIEW_STONES = 6
PREVIEW_REQUIRED_XP = 100
PREVIEW_CAMERA_SPEED = 4
PREVIEW_SPAWN = (27.1, 25)
PREVIEW_STONE_CELLS = ((24, 26), (26, 27), (29, 25), (22, 25))

# main.py가 쓰는데 config 정리 때 빠져 오류가 나던 값 (Desktop\config.py 138~140줄 값)
PREVIEW_STONE_GAIN = 3      # 건축가가 F키로 돌을 주울 때 늘어나는 개수
PREVIEW_STONE_RANGE = 1.6   # 돌을 주울 수 있는 거리 (타일)
PREVIEW_CORE_HP = 800       # 화면에 표시할 거점 체력

# 플레이어가 들고 있는 무기 그림의 경로입니다.
PREVIEW_WEAPON_SPRITES = {
    "smg": "game/weapons/smg.png",
    "rifle": "game/weapons/rifle.png",
}
PREVIEW_RESULT_SIZE = tuple(UI_LAYOUT["result"]["banner_size"])

# =====================================================================
# 18. 스토리 (오프닝·엔딩)
# =====================================================================
# 오프닝과 엔딩의 이미지, 제목, 자막 및 배경음입니다.
STORY_SEQUENCES = {
    "intro": {
        "music": "intro",
        "scenes": [
            ("intro/scene_01.png", "인류의 희망", (
                "인류는 오랜 연구 끝에 암을 치료할 수 있는 새로운 치료제를 개발했다.",
                "수많은 환자에게 희망을 안겨 줄 위대한 발견이었다.",
            )),
            ("intro/scene_02.png", "임상 시험", (
                "마침내 인간을 대상으로 한 임상 시험이 시작되었다.",
                "초기 결과는 성공적이었다. 그러나 연구진이 예상하지 못한 이상 반응이 나타나기 시작했다.",
            )),
            ("intro/scene_03.png", "돌연변이", (
                "치료제는 예상치 못한 돌연변이 반응을 일으켰다.",
                "환자들은 이성을 잃고 주변 사람들을 공격하기 시작했으며, 공격당한 사람들 역시 감염되기 시작했다.",
            )),
            ("intro/scene_04.png", "문명의 붕괴", (
                "감염은 연구시설을 넘어 도시 전체로 확산되었다.",
                "군대와 정부는 사태를 통제하지 못했고, 인류가 쌓아 올린 문명은 빠르게 무너졌다.",
            )),
            ("intro/scene_05.png", "마지막 희망", (
                "살아남은 연구진은 감염을 막기 위한 연구를 계속했다.",
                "수많은 노력 끝에 마침내 감염을 예방할 수 있는 백신 개발에 성공했다.",
                "그러나 백신을 대량 생산할 수 있는 시설은 감염 지역 밖에 있었다.",
            )),
            ("intro/scene_06.png", "최후의 임무", (
                "백신을 운반하기 위해 구조 헬리콥터가 파견되었다.",
                "하지만 착륙장 주변으로 수많은 감염자가 몰려들고 있었다.",
                "헬리콥터가 도착할 때까지 착륙장을 사수하고, 인류의 마지막 희망을 지켜라.",
            )),
        ],
    },
    "ending": {
        "music": "ending",
        "scenes": [
            ("ending/scene_01.png", "임무 완수", (
                "치열한 전투 끝에 착륙장을 지켜내는 데 성공했다.",
                "마침내 구조 헬리콥터가 도착했고, 생존자들은 백신을 싣고 감염 지역을 벗어났다.",
            )),
            ("ending/scene_02.png", "희망의 전달", (
                "백신은 무사히 연구시설에 전달되었다.",
                "연구진은 백신의 대량 생산에 착수했고, 인류는 감염에 맞설 수단을 얻게 되었다.",
            )),
            ("ending/scene_03.png", "인류의 반격", (
                "백신은 세계 곳곳의 생존자들에게 전달되었다.",
                "새로운 감염은 점차 줄어들었고, 인류는 빼앗겼던 도시를 하나씩 되찾기 시작했다.",
            )),
            ("ending/scene_04.png", "새로운 시작", (
                "무너진 세상을 되돌리기까지는 오랜 시간이 필요할 것이다.",
                "그러나 당신이 지켜낸 희망은 인류에게 다시 시작할 기회를 주었다.",
                "인류는 살아남았다.",
            )),
        ],
    },
}
