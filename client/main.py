"""클라이언트 실행 시작점 (🎮 클라이언트팀)

실행 (프로젝트 맨 위 폴더에서, 서버를 먼저 켠 뒤): python -m client.main
1주차 목표용 최소 버전: 서버에 접속해서 join 을 보내고 welcome 을 받으면 성공.
"""

from common import settings
from client.network import ServerConnection


def main():
    name = input("플레이어 이름: ").strip() or "플레이어"

    # 서버 접속 → join 보내기 → welcome 받기
    connection = ServerConnection(settings.HOST, settings.PORT)
    player_id = connection.join(name)
    print(f"[클라이언트] 접속 성공! 내 player_id = {player_id}")

    # TODO(클라이언트팀): 게임 라이브러리(pygame 등)를 정하면 여기서 게임 창과 게임 루프 시작
    #   1) 키 입력 읽기 → connection.send_input(keys)
    #   2) 서버가 보낸 state 받기 → renderer 로 그리기

    connection.leave()


if __name__ == "__main__":
    main()
