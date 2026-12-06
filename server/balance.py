"""밸런스 값 (서버 전용). 피해 공식, 웨이브별 기준값, 상점·골드 값을 한곳에 모은 파일.

- 기준: MOSTER_TEST/몬스터 기획.txt '밸런스 규칙'
- 플레이테스트로 숫자를 바꿀 때는 이 파일만 고치면 된다.
- 몬스터 HP / def는 고정값이 아니라 웨이브의 기준 공격력 A에 대한 비율로 정한다.
    def = 비율 × A,  HP = 목표 타수 × (A - def)   (비율·타수는 server/monsters.py 각 클래스)
- 몬스터 공격력은 기획서 값 그대로 두고, 플레이어에게 줄 때만 × H/100 (battlefield.hit_player).
  거점·구조물에는 그대로 들어간다 (거점·구조물은 상점으로 강해지지 않으므로).
"""

from common import protocol as P

# ---------------------------------------------------------------
# 피해 공식: max(atk × 0.1, atk - def)
# ---------------------------------------------------------------
MIN_DAMAGE_RATIO = 0.1  # 피해 하한 = 공격력의 10% (방어력이 높아도 0이 되지 않음)


def calc_damage(atk, defense):
    """피해 = max(atk × 0.1, atk - def)"""
    return max(atk * MIN_DAMAGE_RATIO, atk - defense)


# ---------------------------------------------------------------
# 웨이브별 기준값 (웨이브 시작 시점 = 직전 상점에서 산 것까지 포함)
# ---------------------------------------------------------------
WAVE_COUNT = 5
WAVE_A = {1: 60, 2: 70, 3: 80, 4: 90, 5: 100}  # 기준 공격력 (평균 플레이어)
WAVE_H = {1: 120, 2: 140, 3: 160, 4: 180, 5: 200}  # 기준 체력 (평균 플레이어)


def clamp_wave(wave):
    return max(1, min(WAVE_COUNT, int(wave)))


def wave_a(wave):
    return WAVE_A[clamp_wave(wave)]


def wave_h(wave):
    return WAVE_H[clamp_wave(wave)]


def player_damage_mul(wave):
    """몬스터가 플레이어에게 주는 피해 배율 = H / 100"""
    return wave_h(wave) / 100


# 자폭형·둥지 분열체 폭발이 다른 몬스터에게 주는 피해 = 1.2 × A (일반형 한 방)
BLAST_VS_MONSTER_RATIO = 1.2

# ---------------------------------------------------------------
# 웨이브 구성 (보스 순서·특수 몬스터 무리는 제안값 - 회의 확인 필요)
# 소환은 게임 진행 담당이 battlefield.spawn(kind)로 한다. 무리 수는 인원 수만큼 배로.
# ---------------------------------------------------------------
WAVE_BOSS = {3: P.MK_BOSS_IRON, 4: P.MK_BOSS_TRANSPORT, 5: P.MK_BOSS_NEST}
WAVE_ELITE = {  # 1·2웨이브: 보스 대신 특수 몬스터 무리 (1인 기준 마리 수)
    1: {P.MK_ARMORED: 2, P.MK_BREAKER: 3, P.MK_TRANSPORT: 2},  # 장갑 행렬
    2: {P.MK_ARMORED: 3, P.MK_BREAKER: 4, P.MK_TRANSPORT: 2, P.MK_ARTILLERY: 2, P.MK_SNIPER: 2},  # 강습 부대
}

# ---------------------------------------------------------------
# 상점·골드 (상점·게임 진행 담당이 쓰는 값. 골드는 팀 공유, 가격은 플레이어마다 오름)
# ---------------------------------------------------------------
PLAYER_BASE = {"atk": 50, "hp": 100}  # 시작 공격력·체력 (방어력 없음, 공격속도 고정)
SHOP = {
    #        1회 상승량, 첫 가격, 구매할 때마다 오르는 가격
    "atk": {"step": 10, "price": 100, "price_step": 50},
    "hp": {"step": 20, "price": 80, "price_step": 40},
    "spd": {"step": 0.25, "price": 100, "price_step": 0},
}
SPD_CAP_TILES = 3.0  # 이동속도 상한(초당 타일). 돌진 피하기·수송형 기믹 유지용
START_GOLD_PER_PLAYER = 180  # 0웨이브 상점용
KILL_GOLD = 5  # 몬스터 1마리 처치 (보스·보스 소환 몬스터는 0)
WAVE_CLEAR_GOLD = {1: 100, 2: 100}  # 1인당
BOSS_CLEAR_GOLD = {3: 200, 4: 200}  # 1인당 (5웨이브는 게임 종료)
