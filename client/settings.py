"""클라이언트 설정값 (화면 크기, 색, FPS 등)."""

SCREEN_W = 800  # 화면 가로 (front-end 브랜치 화면UI.py와 같게 맞춤)
SCREEN_H = 600  # 화면 세로
FPS = 60  # 클라이언트 그리기 횟수 (서버 TICK_RATE와 따로)
TITLE = "Python Game Team Project"

DEFAULT_SERVER = "127.0.0.1"  # 혼자 할 때는 내 PC에서 서버를 띄워 접속

# 색 (R, G, B)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (120, 120, 120)
RED = (220, 60, 60)
GREEN = (60, 200, 90)
BLUE = (60, 120, 220)
