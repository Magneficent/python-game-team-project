DEFAULT_HOST = "127.0.0.1" #루프백 주소
PORT = 1203
MAX_PLAYERS = 4

TICK_RATE = 30
DT = 1.0 / TICK_RATE

#맵(타일) 크기
MAP_W = 120
MAP_H = 70

#거점
BASE_TILES = [(), (), (), ()] # 거점 좌표
BASE_X, BASE_Y = #거점 중심 좌표
BASE_HITBOX = #피격 판정 범위
BASE_MAX_HP = #거점 체력

#배치 오브젝트
ROCKS = [
    #오브젝트 좌표
]

#플레이어
PLAYER_HITBOX = 
PLAYER_SPEED = 
PLAYER_MAX_HP =

#총알
FIRE_RATE = #연사 속도
BULLET_SPEED = #총알 속도
BULLET_LIFE_TIME = #총알 수명
BULLET_DAMAGE = #총알 기본 데미지


#건축
BUILD_RANGE = #건축 가능 거리(플레이어 기준)

#몬스터
MONSTER_TYPES = {

}

BREAK_TIME = 30.0 #웨이브 사이 쉬는시간
END_SCREEN_TIME = 10.0 #게임 종료 후 돌이가느 시간