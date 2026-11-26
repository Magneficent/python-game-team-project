# 2026-11-26 서버·클라이언트 exe 하나로 합치기

## 무엇을, 왜
- 서버 exe와 클라이언트 exe를 따로 나눠 쓰기 번거로워서 `run.py` 하나로 둘 다 실행하게 하고, 이를 `release/PythonGame.exe`로 만들었습니다.
- 실행 방식
  - 옵션 없음 (더블클릭): 서버를 백그라운드 스레드로 켜고 클라이언트 창을 띄움. 포트 5555가 이미 쓰이면 서버 없이 클라이언트만
  - `--server`: 서버만 / `--client`: 클라이언트만
- 게임 창을 닫으면 서버도 같이 꺼집니다 (daemon 스레드).

## 바뀐 파일
- `run.py` (새로 만듦)
- `release/PythonGame.exe` (PyInstaller 6.22.3, Python 3.13, onefile, 약 27MB)
- `README.md` (실행 방법, exe 다시 만드는 명령)
- `.gitignore` (build/, dist/, *.spec)

## 확인
- 옵션 없이 실행: 서버에 ping → pong, 클라이언트 프로세스 유지
- `--server`: ping → pong
- `--client`: 서버 없이 클라이언트만 실행 (5555 응답 없음 확인)

## 남은 일
- 코드가 바뀌면 exe를 다시 빌드해서 올려야 합니다 (README 명령)
- exe를 저장소에 계속 올리면 저장소 용량이 커집니다 → 나중에는 GitHub Releases에 올리는 것을 권장
