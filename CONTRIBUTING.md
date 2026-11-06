# 협업 규칙

Git이 처음이라면 [docs/GitHub_입문_가이드.md](docs/GitHub_입문_가이드.md)를 먼저 읽어 주세요.

## 매일 하는 작업 순서

```bash
# 1) main 최신으로 받기
git switch main
git pull

# 2) 내 작업 브랜치 만들기
git switch -c feature/client-login-screen

# 3) 코드 수정 → 확인
git status
git diff

# 4) 커밋 (작게, 자주)
git add 파일이름
git commit -m "feat: 로그인 화면 추가"

# 5) 올리기 (처음 한 번만 -u origin 브랜치이름)
git push -u origin feature/client-login-screen

# 6) GitHub 에서 Pull Request 만들기 → 리뷰 받기 → merge
```

## 브랜치 이름

| 접두어 | 용도 | 예 |
|---|---|---|
| `feature/server-` | 서버 새 기능 | `feature/server-collision` |
| `feature/client-` | 클라이언트 새 기능 | `feature/client-hud` |
| `feature/common-` | 공용(통신 규약 등) | `feature/common-protocol` |
| `fix/` | 버그 수정 | `fix/server-disconnect-crash` |
| `docs/` | 문서 | `docs/readme-run` |

영어 소문자와 하이픈(`-`)만 씁니다.

## 커밋 메시지

`<종류>: <무엇을 했는지>` 형식으로 씁니다.

- `feat: 플레이어 점프 추가`
- `fix: 접속 끊길 때 서버가 멈추는 문제 수정`
- `docs: README 실행 방법 추가`
- `refactor: 적 이동 코드 정리`

## 폴더 담당

| 폴더 | 담당 | 규칙 |
|---|---|---|
| `server/` | 🖥️ 서버팀 | 클라이언트팀이 고쳐야 하면 먼저 말하기 |
| `client/` | 🎮 클라이언트팀 | 서버팀이 고쳐야 하면 먼저 말하기 |
| `common/` | 🤝 공용 | **서버·클라이언트 각 1명씩 승인**해야 merge |

## Pull Request

- PR 하나에는 기능 하나만 담습니다 (작을수록 리뷰가 쉬움).
- 최소 1명 승인 후 merge, 자기 PR을 혼자 merge 하지 않기
- merge 방식은 **Squash and merge** 로 통일
- merge 후 브랜치는 삭제 (PR 화면의 Delete branch)

## 절대 하지 말 것

- `main`에 직접 push
- `git push --force`
- 비밀번호·API 키·개인정보 커밋
- 100MB 넘는 파일, 빌드 결과물 커밋
- 뜻을 모르는 명령어(`reset --hard`, `clean -fd`, `rebase` 등) 실행 → 먼저 팀에 물어보기
