"""게임 화면 그리기 (월드 좌표 -> 화면 좌표)."""

TILE = 32  # 월드 1칸이 화면에서 몇 픽셀인지 (임시값)


def world_to_screen(x, y, camera=(0, 0)):
    """서버가 보낸 월드 좌표를 화면 좌표로 바꾼다.

    지금은 위에서 내려다보는 직각 2D 기준.
    TODO: 쿼터뷰로 정해지면 이 함수만 바꾸면 된다.
    """
    cx, cy = camera
    return int((x - cx) * TILE), int((y - cy) * TILE)


def draw_world(surface, state, my_id):
    """state 메시지를 받아 플레이어·몬스터 등을 그린다."""
    # TODO: 맵 타일, 플레이어(본인/동료 구분), 몬스터, 총알, 건물, 이펙트
    #       이전 state와 보간해서 부드럽게 움직이기
    pass


def draw_hud(surface, state, my_status):
    """체력·골드·타이머·남은 몬스터 같은 화면 위 정보."""
    # TODO
    pass
