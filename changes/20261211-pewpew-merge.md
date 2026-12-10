# 2026-12-11 feature/pewpew에 main 병합 (PR #14 충돌 해결)

## 무엇을, 왜
- PR #14(feature/pewpew)가 오래된 커밋(4c8d0a0)에서 갈라져 main과 충돌이 나서, main을 feature/pewpew에 병합해 충돌을 풀었음
- 사용자가 지운 `README.md`, `run.py`, `solo/코드_설명.md`를 먼저 커밋한 뒤 병합

## 충돌 해결
- `solo/config.py` (add/add): feature/pewpew 쪽을 남김 (main에 있던 `SHOP`·`AGUMENTS`·`weapons` 21줄은 문법 오류 코드라 빠짐)
- `README.md` (modify/delete): 삭제
- 자동 병합: `.txt`, `GitHub_입문_가이드.md`, `requirements.txt`는 main(#13)처럼 삭제됨

## 확인 결과
- 병합 뒤 `solo/` 내용은 병합 전 feature/pewpew와 같음
- `solo/*.py` 구문 검사 통과 (게임 실행 시험은 하지 않음)

## 남은 일
- GitHub PR #14에서 Merge

## 추가 (같은 날)
- 사용자 요청으로 `GitHub_입문_가이드.md`를 병합 전 feature/pewpew(3b1c681) 내용 그대로 되살림
