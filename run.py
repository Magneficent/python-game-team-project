"""서버와 클라이언트를 하나로 실행하는 시작 파일 (exe도 이 파일로 만든다).

사용법 (저장소 맨 위 폴더에서, exe는 python run.py 대신 PythonGame.exe)
    python run.py            서버 + 클라이언트 같이 실행 (방을 만드는 사람)
    python run.py --client   클라이언트만 실행 (다른 사람 방에 들어가는 사람)
    python run.py --server   서버만 실행 (게임 창 없이 서버만)
"""

import sys
import threading


def run_server():
    from server.server import Server

    Server().start()


def run_server_background():
    """서버를 별도 스레드로 띄운다. 포트가 이미 쓰이고 있으면 서버 없이 계속."""

    def target():
        try:
            run_server()
        except OSError as e:
            # 이미 서버가 켜져 있는 등 포트(5555)를 못 쓰는 경우
            print("[run] 서버를 시작하지 못함 (클라이언트만 실행):", e)

    # daemon=True: 게임 창을 닫으면 서버 스레드도 같이 종료
    threading.Thread(target=target, daemon=True).start()


def run_client():
    from client.main import App

    App().run()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--server":
        run_server()
    elif mode == "--client":
        run_client()
    else:
        run_server_background()
        run_client()


if __name__ == "__main__":
    main()
