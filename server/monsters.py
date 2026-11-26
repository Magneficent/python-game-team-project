"""몬스터 (서버 전용). 이동·목표 선택·공격 같은 '두뇌'를 계산한다.

클라이언트는 state.monsters로 받은 위치를 그리기만 한다.
"""


class Monster:
    def __init__(self, mid, kind, x, y, hp):
        self.id = mid
        self.kind = kind  # 몬스터 종류 이름
        self.x = x  # 월드 좌표
        self.y = y
        self.hp = hp

    def update(self, dt, game):
        """매 틱 호출. game으로 플레이어·거점 위치를 볼 수 있다."""
        # TODO: 목표 선택, 이동(흐름장 따라가기), 공격
        pass

    def state_row(self):
        """state 메시지에 들어갈 한 줄."""
        return [self.id, self.kind, round(self.x, 2), round(self.y, 2), self.hp]


def build_flow_field(grid, goal):
    """거점(goal)까지의 길찾기 표를 만든다.

    grid: 2차원 리스트 (True = 지나갈 수 없음)
    goal: (x, y) 칸 좌표
    반환: 칸마다 goal까지의 거리 (BFS)
    """
    # TODO: BFS로 구현 (건물이 놓이거나 부서질 때만 다시 계산)
    raise NotImplementedError
