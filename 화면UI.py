import sys
import pygame

# 색 정의
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# 파이게임 초기화 및 설정
pygame.init()
pygame.display.set_caption("Pygame")
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()
font = pygame.font.Font(None, 80)


def main():
    tmr = 0  # 타이머/카운터 변수

    while True:
        tmr += 1  # 프레임마다 카운트 증가

        # 이벤트 처리
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        # 화면 그리고 텍스트 출력
        txt = font.render(str(tmr), True, WHITE)
        screen.fill(BLACK)
        screen.blit(txt, [300, 200])

        # 화면 업데이트 및 FPS 설정 (초당 30프레임)
        pygame.display.update()
        clock.tick(60)


if __name__ == "__main__":
    main()
    
    dwfwe