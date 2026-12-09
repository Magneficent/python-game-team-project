#게임 설정 값, 데이터 모음



#상점 구매 아이템 종류
SHOP = {
    {"name": "회복약", "price": 50, "event": "heal"},
    {"name": "데미지 증가", "price": 100, "event": "dmg_up"},
    {"name": "체력 증가", "price": 100, "event": "hp_up"},
    {"name": "이동속도 증가", "price": 100, "event": "speed_up"}
}

#증강 종류
AGUMENTS = {
    {"name": "granade", "character": "assault", "content": "Q키로 광역 딜을 넣습니다."},
    {"name": "akimbo", "character": "assault", "content": "무기 2개를 동시에 사용합니다."},
    {"name": "vampire", "character": "assault", "content": "입힌 피해만큼 체력을 회복합니다."},
    {"name": "burst", "character": "assault", "content": "무기를 바꾸면 5초간 데미지가 2배로 증가합니다."},
    {"name": "shield", "character": "tanker", "content": "본인에게 방어막을 부여합니다."},
    {"name": "giant", "character": "tanker", "content": "최대 체력의 10%(임시)만큼 공격력이 증가합니다"},
    {"name": "reflex", "character": "tanker", "content": "입힌 피해의 10%(임시)를 가까운 적에게 돌려줍니다."},
    {"name": "invinc", "character": "tanker", "content": "5초간 무적상태가 됩니다."},
    {"name": "chargeshot", "character": "scout", "content": "차징시 적을 관통합니다."},
    {"name": "avoid", "character": "scout", "content": "일정 확률로 피격을 무시합니다."},
    {"name": "doubleup", "character": "scout", "content": "5초간 이동속도가 2배 증가합니다."},
    {"name": "knockback", "character": "scout", "content": "공격을 받은 적이 밀려납니다."},
    {"name": "master", "character": "builder", "content": "배치 가능한 건축물의 종류가 늘어납니다."},
    {"name": "suicide", "character": "builder", "content": "배치된 모든 건축물을 폭파시키고, 주변에 데미지를 넣습니다."},
    {"name": "healdrone", "character": "builder", "content": "거점을 자동 수리하는 드론을 배치합니다."},
    {"name": "def_base", "character": "builder", "content": "5초간 거점이 무적상태가 됩니다."},
}

#총알
BULLET_SPEED = 500 #탄속
BULLET_LIFE = 3.0 #총알 사거리(수명:초)
BULLET_RADIUS = 1.5 #총알 크기

#총
weapons ={
    {"name": "submachinegun", "rapid": 500, "dmg": 7, "reroad": 1.5, "ammo": 30}
    {"name": "pistol"}
}
