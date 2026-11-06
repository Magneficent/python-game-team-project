"""서버 실행 시작점

실행 (프로젝트 맨 위 폴더에서): python -m server.main
"""

from common import settings
from server.network import GameServer


def main():
    # 서버를 만들고 클라이언트 접속을 기다린다
    server = GameServer(settings.HOST, settings.PORT)
    try:
        server.run()
    except KeyboardInterrupt:
        # Ctrl + C 로 종료할 때 긴 오류 메시지 대신 한 줄만 출력
        print("\n[서버] 종료합니다.")


if __name__ == "__main__":
    main()
