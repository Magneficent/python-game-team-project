"""좌표 계산 도구 (서버 전용, 표준 라이브러리만).

서버에는 pygame이 없으므로 pygame.Vector2 / pygame.Rect 대신 쓴다.
모든 값은 타일 단위 실수 (1 = 1타일).
"""

import math


class Vec:
    """2차원 벡터 (x, y). y는 화면처럼 아래로 갈수록 커진다."""

    __slots__ = ("x", "y")

    def __init__(self, x=0.0, y=0.0):
        if isinstance(x, (Vec, tuple, list)):
            x, y = x[0], x[1]
        self.x = float(x)
        self.y = float(y)

    def __getitem__(self, i):
        return (self.x, self.y)[i]

    def __iter__(self):
        yield self.x
        yield self.y

    def __add__(self, o):
        return Vec(self.x + o[0], self.y + o[1])

    def __sub__(self, o):
        return Vec(self.x - o[0], self.y - o[1])

    def __mul__(self, k):
        return Vec(self.x * k, self.y * k)

    __rmul__ = __mul__

    def __truediv__(self, k):
        return Vec(self.x / k, self.y / k)

    def __neg__(self):
        return Vec(-self.x, -self.y)

    def __repr__(self):
        return f"Vec({self.x:.2f}, {self.y:.2f})"

    def copy(self):
        return Vec(self.x, self.y)

    def length_squared(self):
        return self.x * self.x + self.y * self.y

    def length(self):
        return math.hypot(self.x, self.y)

    def normalize(self):
        n = self.length()
        return Vec(self.x / n, self.y / n) if n > 1e-12 else Vec()

    def dot(self, o):
        return self.x * o[0] + self.y * o[1]

    def distance_to(self, o):
        return math.hypot(self.x - o[0], self.y - o[1])

    def rotate(self, deg):
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        return Vec(self.x * c - self.y * s, self.x * s + self.y * c)

    def angle(self):
        """방향 각도(도). 0 = 오른쪽, 시계 방향(화면 기준)으로 증가."""
        return math.degrees(math.atan2(self.y, self.x))

    def angle_to(self, o):
        """self 방향에서 o 방향까지 돌아야 하는 각도(-180~180)."""
        a = math.degrees(math.atan2(o[1], o[0]) - math.atan2(self.y, self.x))
        return (a + 180) % 360 - 180


class Box:
    """축에 나란한 사각형 (거점, 구조물, 보스 몸체)."""

    __slots__ = ("x", "y", "w", "h")

    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = float(x), float(y), float(w), float(h)

    @classmethod
    def centered(cls, center, w, h):
        return cls(center[0] - w / 2, center[1] - h / 2, w, h)

    @property
    def left(self):
        return self.x

    @property
    def right(self):
        return self.x + self.w

    @property
    def top(self):
        return self.y

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def center(self):
        return Vec(self.x + self.w / 2, self.y + self.h / 2)

    def inflate(self, d):
        """사방으로 d만큼 넓힌 새 사각형 (d가 음수면 좁힘)."""
        return Box(self.x - d, self.y - d, self.w + 2 * d, self.h + 2 * d)

    def contains(self, p):
        return self.left <= p[0] <= self.right and self.top <= p[1] <= self.bottom

    def overlaps(self, o):
        return (self.left < o.right and o.left < self.right
                and self.top < o.bottom and o.top < self.bottom)  # fmt: skip

    def nearest_point(self, p):
        return Vec(clamp(p[0], self.left, self.right), clamp(p[1], self.top, self.bottom))

    def circle_hits(self, center, r):
        return self.nearest_point(center).distance_to(center) <= r

    def clip_segment(self, a, b):
        """선분 a->b가 이 사각형에 처음 들어가는 점 (안 지나가면 None). Liang-Barsky."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, a[0] - self.left), (dx, self.right - a[0]),
                     (-dy, a[1] - self.top), (dy, self.bottom - a[1])):  # fmt: skip
            if abs(p) < 1e-12:
                if q < 0:
                    return None
                continue
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return None
        return Vec(a[0] + dx * t0, a[1] + dy * t0)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))
