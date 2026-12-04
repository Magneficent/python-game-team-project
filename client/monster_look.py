"""몬스터 종류별 모양 (색·크기·이름). 서버는 kind 코드만 보내고 모양은 클라이언트가 정한다.

크기(반지름)는 server/monsters.py의 RADIUS와 같게 맞춘다 (타일 단위).
"""

from common import protocol as P

# kind -> (색, 반지름(타일), 머리 위 이름, 원거리 여부)
LOOK = {
    P.MK_BASE_MELEE: ((200, 70, 60), 0.35, "기본", False),
    P.MK_ARMORED: ((150, 40, 40), 0.42, "장갑", False),
    P.MK_TRANSPORT: ((230, 110, 50), 0.45, "수송", False),
    P.MK_BASE_RANGED: ((210, 90, 90), 0.35, "원기본", True),
    P.MK_ARTILLERY: ((240, 170, 60), 0.35, "포격", True),
    P.MK_SNIPER: ((250, 120, 120), 0.35, "저격", True),
    P.MK_PLAYER_MELEE: ((70, 120, 210), 0.35, "기본", False),
    P.MK_SUICIDE: ((230, 60, 160), 0.35, "자폭", False),
    P.MK_BREAKER: ((60, 80, 170), 0.4, "돌파", False),
    P.MK_PLAYER_RANGED: ((90, 160, 230), 0.35, "원기본", True),
    P.MK_MACHINE_GUN: ((120, 200, 220), 0.35, "기관총", True),
    P.MK_PUDDLE: ((150, 100, 220), 0.35, "장판", True),
    P.MK_BOSS_TRANSPORT: ((200, 95, 45), 1.5, "보스", False),
    P.MK_BOSS_NEST: ((110, 165, 60), 1.5, "둥지", False),
    P.MK_NEST_SPLIT: ((150, 195, 70), 1.0, "분열체", False),
    P.MK_BOSS_IRON: ((125, 135, 160), 1.0, "철갑", False),
}
UNKNOWN = ((255, 0, 255), 0.35, "?", False)

BOSS_HALF = 1.5  # 생체 전함 본체 정사각형 반 변(타일) -> 3x3 타일 (임시값)
# 보스 종류 -> 정사각형 몸통 반 변(타일). server/monsters.py의 HALF와 같게 맞춘다
BOSS_HALVES = {
    P.MK_BOSS_TRANSPORT: 1.5,
    P.MK_BOSS_NEST: 1.5,
    P.MK_NEST_SPLIT: 1.0,
    P.MK_BOSS_IRON: 1.0,
}
BOSS_TURRET_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))  # state.boss.turrets 순서 (우·좌·하·상)
BOSS_TURRET_R = 0.3
BOSS_CANNON_R = 0.45

FUSE_BLAST_RADIUS = 2  # 자폭 범위 표시(타일)
SPLIT_BLAST_RADIUS = 2.5  # 둥지 분열체 자폭 범위 표시(타일)
STUN_BODY_COLOR = (230, 230, 230)  # 보스 경직 / 기절 중 몸 색
IRON_RAGE_COLOR = (210, 80, 70)  # 철갑 파쇄자 광폭화 몸 색
IRON_PLATE_COLOR = (215, 225, 240)  # 철갑 파쇄자 장갑판
IRON_PLATE_BROKEN = (70, 70, 80)  # 깨진 장갑판

# 돌진 경로 (state.lanes의 style) -> (채우기 RGBA, 테두리)
LANE_COLORS = {
    P.LANE_CHARGE: ((240, 200, 70, 45), (240, 200, 70)),
    P.LANE_WARN: ((240, 200, 70, 45), (240, 200, 70)),
    P.LANE_LOCK: ((230, 80, 60, 70), (240, 90, 70)),
}
# 산성 분출 부채꼴 (state.cones의 style) -> (채우기 RGBA, 테두리)
CONE_COLORS = {
    P.CONE_WARN: ((150, 220, 60, 45), (150, 220, 60)),
    P.CONE_LOCK: ((230, 80, 60, 60), (240, 90, 70)),
    P.CONE_FIRE: ((170, 230, 60, 150), (200, 250, 90)),
}
MG_SPREAD_DEG = 20  # 기관총 부채꼴 표시(도)
DEATH_ANIM_TIME = 0.4  # 사망 모션(초)
LOB_ARC_HEIGHT = 1.5  # 포물선 탄 최고 높이(타일)

# 탄환 색: src가 "p"면 플레이어, 아니면 몬스터 색
PLAYER_BULLET_COLOR = (80, 200, 100)

# 피해 숫자 색 (EV_DAMAGE의 target)
DAMAGE_COLORS = {
    P.DMG_MONSTER: (240, 240, 240),
    P.DMG_PLAYER: (220, 60, 60),
    P.DMG_BASE: (240, 150, 40),
    P.DMG_STRUCTURE: (250, 220, 70),
    P.DMG_PART: (250, 220, 70),
}

# 폭발 원 색 (EV_EXPLOSION의 src)
EXPLOSION_COLORS = {"suicide": (220, 60, 60), "artillery": (240, 150, 40), "spore": (240, 150, 40),
                    "split": (220, 60, 60)}  # fmt: skip

# 알림 문구 (EV_NOTICE의 code)
NOTICE_TEXT = {
    P.NOTICE_UNSTOPPABLE: ("저지 불가", (250, 220, 70)),
    P.NOTICE_DESTROYED: ("파괴!", (220, 60, 60)),
    P.NOTICE_PART_DISABLED: ("포탑 무력화", (220, 60, 60)),
    P.NOTICE_PLATE_BROKEN: ("장갑판 파괴!", (250, 220, 70)),
    P.NOTICE_RAGE: ("광폭화!", (220, 60, 60)),
    P.NOTICE_CRASH: ("충돌! 기절", (250, 220, 70)),
    P.NOTICE_SPOTTED: ("발견!", (240, 150, 40)),
    P.NOTICE_FUSE: ("자폭 준비!", (220, 60, 60)),
    P.NOTICE_BOSS_CLEAR: ("보스 클리어!", (250, 220, 70)),
}


def look(kind):
    return LOOK.get(kind, UNKNOWN)
