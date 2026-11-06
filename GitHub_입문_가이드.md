# GitHub 처음 쓰는 사람을 위한 협업 가이드

> 이 문서는 GitHub를 한 번도 써 본 적 없는 팀원이 **함께 프로젝트를 만들 수 있도록** 정리한 안내서입니다.
> 처음부터 끝까지 한 번 읽고, 이후에는 필요한 부분만 찾아 보세요.
> 맨 아래에 **명령어 요약표**와 **문제 해결** 절이 있습니다.

---

## 목차

1. [Git과 GitHub는 뭐가 다른가요?](#1-git과-github는-뭐가-다른가요)
2. [꼭 알아야 할 용어](#2-꼭-알아야-할-용어)
3. [처음 한 번만 하는 준비](#3-처음-한-번만-하는-준비)
4. [프로젝트 내려받기 (clone)](#4-프로젝트-내려받기-clone)
5. [매일 하는 작업 흐름](#5-매일-하는-작업-흐름)
6. [브랜치 (branch) 다루기](#6-브랜치-branch-다루기)
7. [커밋 (commit) 잘 하는 법](#7-커밋-commit-잘-하는-법)
8. [Pull Request (PR) 만들고 리뷰하기](#8-pull-request-pr-만들고-리뷰하기)
9. [충돌 (conflict) 해결하기](#9-충돌-conflict-해결하기)
10. [.gitignore: 올리면 안 되는 파일 막기](#10-gitignore-올리면-안-되는-파일-막기)
11. [Issue로 할 일 관리하기](#11-issue로-할-일-관리하기)
12. [저장소 관리자(팀장)가 할 일](#12-저장소-관리자팀장가-할-일)
13. [절대 하면 안 되는 것 / 주의할 점](#13-절대-하면-안-되는-것--주의할-점)
14. [실수했을 때 되돌리기](#14-실수했을-때-되돌리기)
15. [자주 겪는 문제와 해결](#15-자주-겪는-문제와-해결)
16. [명령어 요약표](#16-명령어-요약표)
17. [우리 팀 규칙 (예시)](#17-우리-팀-규칙-예시)

---

## 1. Git과 GitHub는 뭐가 다른가요?

| 구분 | Git | GitHub |
|---|---|---|
| 정체 | 내 컴퓨터에 설치하는 **프로그램** | 인터넷에 있는 **웹사이트(서비스)** |
| 하는 일 | 파일의 변경 기록(버전)을 저장·관리 | Git 저장소를 인터넷에 올려 **여러 사람이 공유** |
| 비유 | 게임의 "세이브 기능" | 세이브 파일을 올려 두는 "클라우드 + 단톡방" |

- **Git** 덕분에 "어제 버전으로 돌아가기", "누가 언제 무엇을 바꿨는지 보기"가 가능합니다.
- **GitHub** 덕분에 팀원 모두가 같은 프로젝트를 내려받고, 각자 고친 것을 합칠 수 있습니다.
- 카톡으로 `최종_진짜최종_v3.zip`을 주고받던 방식을 대체한다고 생각하면 됩니다.

---

## 2. 꼭 알아야 할 용어

| 용어 | 뜻 | 쉬운 비유 |
|---|---|---|
| **Repository (저장소, repo)** | 프로젝트 폴더 + 그 폴더의 모든 변경 기록 | 프로젝트 전용 금고 |
| **Local (로컬)** | 내 컴퓨터에 있는 저장소 | 내 책상 |
| **Remote (원격, origin)** | GitHub에 있는 저장소 | 팀 공용 책장 |
| **Clone** | 원격 저장소를 내 컴퓨터로 처음 복사 | 공용 책장의 책을 통째로 복사해 오기 |
| **Commit** | 변경 내용을 하나의 "저장 지점"으로 기록 | 게임 세이브 |
| **Push** | 내 커밋을 GitHub로 올리기 | 세이브 파일 업로드 |
| **Pull** | GitHub의 새 커밋을 내 컴퓨터로 받기 | 남이 올린 세이브 다운로드 |
| **Fetch** | 새 커밋이 있는지 확인만 하고 합치지는 않음 | "업데이트 있나?" 확인 |
| **Branch** | 원본을 건드리지 않고 따로 작업하는 갈래 | 평행 세계 |
| **main** | 기본(대표) 브랜치. 항상 잘 동작해야 하는 버전 | 정식 출시판 |
| **Merge** | 다른 브랜치의 변경을 합치기 | 평행 세계를 하나로 합치기 |
| **Pull Request (PR)** | "제 브랜치를 main에 합쳐 주세요"라는 요청 + 리뷰 공간 | 결재 요청서 |
| **Conflict** | 두 사람이 같은 부분을 다르게 고쳐서 자동으로 합칠 수 없는 상태 | 같은 문장을 둘이 다르게 고침 |
| **Staging (add)** | 다음 커밋에 넣을 파일을 고르는 단계 | 택배 상자에 물건 담기 |
| **HEAD** | 지금 내가 보고 있는 커밋/브랜치 위치 | "현재 위치" 표시 |
| **Issue** | 할 일, 버그, 아이디어를 적는 게시글 | 할 일 포스트잇 |
| **Fork** | 남의 저장소를 내 계정으로 통째로 복사 | (팀 프로젝트에서는 보통 안 씀) |

### 파일이 거치는 3단계

```
[작업 폴더]  --git add-->  [스테이징]  --git commit-->  [로컬 저장소]  --git push-->  [GitHub]
  파일 수정                  커밋할 것 고르기           세이브                          업로드
                                                                     <--git pull--
```

---

## 3. 처음 한 번만 하는 준비

### 3-1. GitHub 계정 만들기

1. https://github.com 접속 → **Sign up**
2. 이메일, 비밀번호, 사용자 이름(username) 입력
   - username은 다른 사람에게 보이고 저장소 주소에도 들어갑니다. 너무 장난스러운 이름은 피하세요.
3. 이메일 인증 완료
4. 팀장에게 **username**을 알려 주세요 (저장소 초대에 필요).

### 3-2. Git 설치

- https://git-scm.com 에서 설치
  - Windows 설치 중 옵션은 대부분 기본값(Next)으로 두면 됩니다.
  - 기본 브랜치 이름을 묻는 화면이 나오면 **"Override ... main"** 을 선택해 `main`으로 설정하세요.
- 설치하면 **Git Bash**라는 터미널이 함께 깔립니다. 이 문서의 명령어는 Git Bash, PowerShell, VS Code 터미널 어디서나 입력할 수 있습니다.
- 설치 확인: 터미널에서 `git --version` → `git version 2.xx...`가 나오면 성공

### 3-3. 터미널 기본 명령 (처음이라면)

Git은 터미널에 명령어를 입력해서 씁니다. 아래 몇 개만 알면 충분합니다.

| 명령 | 뜻 |
|---|---|
| `pwd` | 지금 내가 있는 폴더 경로 보기 |
| `ls` | 지금 폴더 안의 파일 목록 |
| `cd 폴더이름` | 그 폴더로 들어가기 |
| `cd ..` | 한 단계 위 폴더로 |
| `↑` 방향키 | 직전에 입력한 명령 다시 불러오기 |
| `Tab` 키 | 파일·폴더 이름 자동 완성 |

> 💡 VS Code에서 프로젝트 폴더를 열고 `` Ctrl + ` `` 를 누르면 그 폴더에서 바로 터미널이 열려 편합니다.

### 3-4. 내 이름·이메일 등록 (필수)

커밋에 "누가 했는지"가 기록되는데, 그때 쓰일 정보입니다.

```bash
git config --global user.name "홍길동"
git config --global user.email "github가입이메일@example.com"
git config --global init.defaultBranch main

# 확인
git config --global --list
```

> ⚠️ 이메일은 **GitHub에 가입한 이메일**과 같아야 GitHub에서 내 커밋이 내 계정으로 연결됩니다.
> 💡 Windows 사용자는 아래 설정도 함께 해 두세요 (줄바꿈 문제, 한글 파일명 깨짐, 기본 편집기 방지).
> ```bash
> git config --global core.autocrlf true
> git config --global core.quotepath false
> git config --global pull.rebase false
> git config --global core.editor "code --wait"   # VS Code를 쓰는 경우
> ```

### 3-5. 로그인(인증) 관련 주의

- 명령어로 push할 때 **GitHub 비밀번호는 더 이상 쓸 수 없습니다.**
- Windows에서 Git을 설치했다면 처음 push할 때 **브라우저 로그인 창**이 뜨고, 그걸로 로그인하면 됩니다 (Git Credential Manager).
- 그래도 안 되면 GitHub 웹 → `Settings → Developer settings → Personal access tokens`에서 토큰을 만들어 비밀번호 대신 입력합니다. **토큰은 비밀번호와 같으니 절대 공유하지 마세요.**

---

## 4. 프로젝트 내려받기 (clone)

팀장이 저장소를 만들고 여러분을 초대했다고 가정합니다.

### 4-1. 초대 수락

- 이메일로 온 초대 메일의 **View invitation → Accept** 클릭
- 또는 https://github.com/notifications 에서 수락
- ⚠️ 수락하지 않으면 push가 거부됩니다(`403`, `Permission denied`).

### 4-2. clone 하기

1. GitHub 저장소 페이지에서 초록색 **Code** 버튼 → **HTTPS** 탭의 주소 복사
2. 터미널에서:

```bash
# 저장소를 둘 폴더로 이동한 뒤
cd 원하는/폴더/경로
git clone https://github.com/팀장아이디/저장소이름.git
cd 저장소이름
```

### ⚠️ clone 할 때 주의할 점

- **OneDrive, Google Drive, Dropbox 같은 동기화 폴더 안에 clone 하지 마세요.**
  동기화 프로그램이 `.git` 폴더를 건드려 저장소가 깨질 수 있습니다.
  → `C:\dev\` 나 `문서\GitHub\` 같은 일반 폴더를 추천합니다.
- 경로에 **한글·공백·특수문자**가 있으면 일부 개발 도구(빌드 도구, Unity, Android Studio 등)에서 오류가 날 수 있습니다. 가능하면 영어 경로를 쓰세요.
- clone은 **처음 한 번만** 합니다. 이후에는 `pull`로 최신 내용을 받습니다.
- 저장소 폴더 안의 숨김 폴더 **`.git`은 절대 지우거나 옮기지 마세요.** 이 폴더가 곧 모든 기록입니다.

---

## 5. 매일 하는 작업 흐름

> 이 흐름만 몸에 익히면 협업의 80%는 끝입니다.

```
① main 최신으로 받기 (pull)
② 내 작업용 브랜치 만들기
③ 코드 수정
④ 커밋 (자주, 작게)
⑤ push
⑥ GitHub에서 Pull Request 만들기
⑦ 팀원 리뷰 → main에 merge
⑧ 다시 ①로
```

### 명령어로 보면

```bash
# ① main 최신화
git switch main
git pull

# ② 브랜치 만들기 (이름은 작업 내용이 드러나게)
git switch -c feature/login-page

# ③ 코드 수정 ...

# ④ 무엇이 바뀌었는지 확인 후 커밋
git status              # 바뀐 파일 목록
git diff                # 바뀐 내용 자세히
git add 파일이름         # 또는 전부: git add .
git commit -m "로그인 화면 레이아웃 추가"

# ⑤ GitHub로 올리기 (처음 push 할 때만 -u origin 브랜치이름)
git push -u origin feature/login-page
# 두 번째부터는 그냥
git push

# ⑥ GitHub 웹사이트에서 "Compare & pull request" 버튼 클릭
```

---

## 6. 브랜치 (branch) 다루기

### 왜 브랜치를 쓰나요?

- `main`은 **항상 실행되는 상태**여야 합니다.
- 각자 `main`에 바로 올리면, 한 사람의 실수로 모두의 프로젝트가 망가집니다.
- 그래서 **각자 브랜치에서 작업 → PR로 검토 → main에 합치기** 방식을 씁니다.

```
main      ●──────●──────────────●────────●
           \                   /        /
feature/A   ●────●────●───────●        /
                  \                   /
feature/B          ●────●────●───────●
```

### 브랜치 이름 규칙 (예시)

| 접두어 | 용도 | 예 |
|---|---|---|
| `feature/` | 새 기능 | `feature/signup-form` |
| `fix/` | 버그 수정 | `fix/login-crash` |
| `docs/` | 문서 수정 | `docs/readme-setup` |
| `refactor/` | 동작은 그대로, 코드 정리 | `refactor/user-service` |

- 영어 소문자 + 하이픈(`-`) 사용, 공백·한글 금지
- 이름만 보고 무슨 작업인지 알 수 있게

### 자주 쓰는 브랜치 명령

```bash
git branch                 # 내 컴퓨터의 브랜치 목록 (* 가 현재 브랜치)
git branch -a              # GitHub(원격) 브랜치까지 모두
git switch 브랜치이름        # 브랜치 이동
git switch -c 새브랜치이름   # 새로 만들고 이동
git branch -d 브랜치이름     # (merge 끝난) 브랜치 삭제
git fetch --prune          # GitHub에서 지워진 브랜치를 내 목록에서도 정리
```

### ⚠️ 브랜치 주의할 점

- **작업 시작 전 지금 어느 브랜치인지 꼭 확인하세요.** (`git status` 첫 줄의 `On branch ...`)
  `main`에서 실수로 작업하는 일이 가장 흔한 실수입니다.
- 브랜치를 옮기기 전에 수정 중인 파일은 **커밋하거나 stash** 해 두세요. (아래 14절 참고)
- 브랜치는 **작게, 짧게** 유지하세요. 한 브랜치 = 한 기능. 일주일 넘게 붙잡고 있으면 충돌이 커집니다.
- merge가 끝난 브랜치는 지워도 됩니다. (GitHub PR 화면에 **Delete branch** 버튼이 있습니다.)

### 내 브랜치를 main의 최신 내용으로 갱신하기

다른 사람 작업이 main에 먼저 합쳐졌다면, 내 브랜치에도 반영해 두면 나중에 충돌이 줄어듭니다.

```bash
git switch main
git pull
git switch feature/내브랜치
git merge main          # main의 새 내용을 내 브랜치로 가져오기
# 충돌이 나면 9절 참고
git push
```

---

## 7. 커밋 (commit) 잘 하는 법

### 좋은 커밋의 조건

1. **작게**: 한 커밋에는 한 가지 의미의 변경만
   - ❌ "로그인 추가 + 버그 수정 + 디자인 변경"
   - ✅ "로그인 버튼 추가" / "비밀번호 길이 검사 버그 수정"
2. **자주**: 기능 하나가 "일단 동작하는" 단계마다 커밋
3. **동작하는 상태로**: 실행조차 안 되는 상태로 push 하지 않기 (내 브랜치라면 괜찮지만 PR 전엔 반드시 확인)
4. **메시지를 알아볼 수 있게**

### 커밋 메시지 쓰는 법

```
<무엇을 했는지 한 줄 요약 (50자 이내)>

<필요하면 한 줄 띄우고 왜 바꿨는지 자세히>
```

| ❌ 나쁜 예 | ✅ 좋은 예 |
|---|---|
| `수정` | `회원가입 폼에 이메일 형식 검사 추가` |
| `ㅁㄴㅇㄹ` | `메인 화면 버튼 색상을 디자인 시안에 맞춤` |
| `최종` | `게시글 삭제 시 확인 창 띄우기` |
| `asdf` | `README에 실행 방법 추가` |

> 팀에서 접두어를 정해 쓰기도 합니다: `feat: 로그인 추가`, `fix: 저장 오류 수정`, `docs: README 수정`

### ⚠️ 커밋 전 체크리스트

- [ ] `git status`, `git diff --staged`로 **의도한 파일만** 들어가는지 확인
- [ ] 비밀번호, API 키, 개인정보가 들어 있지 않은지 확인 (13절)
- [ ] 빌드 결과물, 라이브러리 폴더(`node_modules`, `build`, `bin`, `obj` 등)가 들어 있지 않은지 확인 (10절)
- [ ] 테스트용으로 넣은 `print`, `console.log` 등을 정리했는지
- [ ] 코드가 실행되는지

---

## 8. Pull Request (PR) 만들고 리뷰하기

### 8-1. PR 만들기

1. 내 브랜치를 push 하면 GitHub 저장소 페이지에 노란 배너 **Compare & pull request**가 뜹니다. 클릭.
   (안 보이면 `Pull requests` 탭 → **New pull request** → `base: main` ← `compare: 내브랜치`)
2. **base가 `main`, compare가 내 브랜치**인지 확인 ← 거꾸로 하면 큰일 납니다
3. 제목과 설명 작성

```markdown
## 무엇을 했나요?
- 로그인 화면 UI 추가
- 아이디/비밀번호 입력칸, 로그인 버튼

## 왜 했나요?
- Issue #3 해결

## 확인 방법
1. 앱 실행
2. 첫 화면에서 로그인 버튼 클릭

## 스크린샷
(화면 캡처를 끌어다 놓으면 첨부됩니다)
```

4. 오른쪽 **Reviewers**에 리뷰할 팀원 지정
5. **Create pull request**

> 💡 설명에 `Closes #3` 이라고 쓰면, PR이 merge 될 때 3번 Issue가 자동으로 닫힙니다.
> 💡 아직 작업 중이지만 미리 보여주고 싶다면 **Create draft pull request**를 고르세요.

### 8-2. PR 리뷰하기 (리뷰어 입장)

1. PR 페이지 → **Files changed** 탭
2. 코드 줄 번호 옆 **+** 버튼 → 그 줄에 댓글 달기
3. 다 봤으면 오른쪽 위 **Review changes**
   - **Comment**: 의견만 남김
   - **Approve**: 승인 (합쳐도 좋다)
   - **Request changes**: 고쳐야 할 게 있음
4. 가능하면 직접 받아서 실행해 보기
   ```bash
   git fetch
   git switch 리뷰할브랜치이름
   ```

### 리뷰 매너

- 사람이 아니라 **코드**에 대해 이야기하기: "이건 틀렸어" → "여기서 값이 비어 있으면 오류가 날 것 같아요"
- 칭찬도 남기기
- 고칠 것은 이유와 함께: "변수명을 `data` 대신 `userList`로 하면 더 읽기 쉬울 것 같아요"
- 리뷰 요청을 받으면 너무 오래 두지 않기 (팀에서 기한을 정해 두면 좋음)

### 8-3. 리뷰 반영하기 (작성자 입장)

- 같은 브랜치에서 수정 → 커밋 → push 하면 **PR에 자동으로 반영**됩니다. PR을 새로 만들 필요 없습니다.
- 반영한 댓글에는 "반영했습니다" 답글을 달고 **Resolve conversation**

### 8-4. Merge 하기

- 승인을 받으면 **Merge pull request** → **Confirm merge**
- merge 방식 3가지 (팀에서 하나로 통일하세요)
  | 방식 | 결과 | 추천 상황 |
  |---|---|---|
  | **Create a merge commit** | 브랜치 커밋 전부 + merge 커밋 | 기본값, 무난함 |
  | **Squash and merge** | 브랜치 커밋을 하나로 합쳐서 | 커밋이 지저분할 때, **초보 팀에 추천** |
  | **Rebase and merge** | 커밋을 main 위에 일렬로 | 익숙해진 뒤에 |
- merge 후 **Delete branch** 클릭
- 모든 팀원은 merge 소식을 들으면 `main`으로 가서 `pull` 받기

### ⚠️ PR 주의할 점

- **자기 PR을 혼자 승인하고 merge 하지 않기** (최소 1명 리뷰)
- PR은 **작게**: 파일 수십 개, 수천 줄짜리 PR은 아무도 제대로 리뷰하지 못합니다
- PR 화면에 `This branch has conflicts that must be resolved`가 뜨면 → 9절대로 충돌 해결 후 push

---

## 9. 충돌 (conflict) 해결하기

### 충돌은 왜 생기나요?

A와 B가 **같은 파일의 같은 줄**을 서로 다르게 고친 뒤 합치려 하면, Git은 어느 쪽이 맞는지 모르기 때문에 사람에게 물어봅니다. 이게 충돌입니다.
**충돌은 실수가 아니라 협업 중 자연스럽게 생기는 일**이니 당황하지 마세요.

### 충돌난 파일 모습

```
<<<<<<< HEAD
const title = "우리 앱";          ← 내 쪽(현재 브랜치) 내용
=======
const title = "팀 프로젝트 앱";    ← 상대 쪽(합치려는 브랜치) 내용
>>>>>>> main
```

### 해결 순서

1. `git status`로 충돌난 파일 확인 (`both modified`라고 표시됨)
2. 파일을 열어 `<<<<<<<`, `=======`, `>>>>>>>` 부분을 찾기
3. 최종적으로 남길 내용만 남기고 **표시 기호 3종을 모두 지우기**
   ```
   const title = "팀 프로젝트 앱";
   ```
4. 저장 후 실행해서 잘 되는지 확인
5. 마무리
   ```bash
   git add 해결한파일
   git commit -m "main 병합 충돌 해결"
   git push
   ```

> 💡 **VS Code**를 쓰면 충돌 부분 위에 `Accept Current Change` / `Accept Incoming Change` / `Accept Both Changes` 버튼이 떠서 클릭으로 고를 수 있습니다.
### ⚠️ 충돌 주의할 점

- 상대방 코드를 **무작정 지우지 마세요.** 애매하면 그 코드를 작성한 팀원에게 물어보세요.
- 표시 기호(`<<<<<<<` 등)를 남긴 채 커밋하면 코드가 망가집니다. 커밋 전 검색해서 확인하세요.
- 겁나서 중간에 포기하고 싶다면: `git merge --abort` → merge 이전 상태로 돌아갑니다.

### 충돌을 줄이는 습관

- 작업 시작 전 **항상 pull**
- 브랜치를 오래 끌지 않기, 자주 main 반영하기
- **같은 파일을 동시에 여러 명이 크게 고치지 않도록** 작업 분배 (누가 어느 파일/기능을 맡는지 미리 정하기)
- 코드 자동 정렬(포매터) 설정을 팀원끼리 통일 — 안 그러면 공백/줄바꿈만으로 충돌이 납니다
- 줄바꿈(CRLF/LF) 문제: Windows 사용자는 `git config --global core.autocrlf true` 권장

---

## 10. .gitignore: 올리면 안 되는 파일 막기

`.gitignore`는 **Git이 무시할 파일 목록**입니다. 저장소 맨 위 폴더에 둡니다.

### 보통 올리지 않는 것

| 종류 | 예 | 이유 |
|---|---|---|
| 비밀 정보 | `.env`, `secrets.json`, `*.key` | 해킹 위험 |
| 라이브러리 | `node_modules/`, `venv/`, `.venv/` | 용량이 크고 설치로 다시 만들 수 있음 |
| 빌드 결과물 | `build/`, `dist/`, `bin/`, `obj/`, `*.class`, `*.exe` | 소스에서 다시 만들 수 있음 |
| 개인 설정 | `.idea/`, `.vscode/`(일부), `*.iml` | 사람마다 달라서 충돌 원인 |
| OS 찌꺼기 | `.DS_Store`, `Thumbs.db`, `desktop.ini` | 쓸모없음 |
| 로그/임시 | `*.log`, `*.tmp` | 쓸모없음 |

### 예시

```gitignore
# 비밀 정보
.env
*.key

# 라이브러리
node_modules/
venv/

# 빌드 결과
build/
dist/
*.class

# IDE / OS
.idea/
.DS_Store
Thumbs.db
```

> 💡 저장소를 만들 때 GitHub에서 **Add .gitignore** 템플릿(언어별)을 고르면 기본 목록이 자동으로 생깁니다.
> 💡 https://www.toptal.com/developers/gitignore 에서 사용하는 언어·도구를 입력하면 만들어 줍니다.
> 💡 Unity, Android Studio, Spring 등 도구별 템플릿이 따로 있으니 꼭 사용하세요.

### ⚠️ 이미 올라간 파일은 .gitignore에 추가해도 계속 추적됩니다

```bash
git rm --cached 파일이름          # 파일은 남기고 Git 추적만 중단
git rm -r --cached 폴더이름/
git commit -m "불필요한 파일 추적 중단"
```

---

## 11. Issue로 할 일 관리하기

카톡으로 "이거 누가 해?" 하는 대신 GitHub **Issues** 탭을 활용하세요.

1. `Issues → New issue`
2. 제목: `[기능] 회원가입 화면`, `[버그] 저장 버튼 눌러도 저장 안 됨`
3. 내용: 무엇을 해야 하는지, 버그라면 재현 방법
4. 오른쪽 설정
   - **Assignees**: 담당자
   - **Labels**: `bug`, `enhancement`, `documentation` 등
   - **Milestone**: 마감 단위 (예: "1차 발표")
5. 각 Issue에는 번호(`#5`)가 붙고, 커밋/PR에서 `#5`라고 쓰면 자동으로 링크됩니다.

> 💡 **Projects** 탭에서 칸반 보드(할 일 / 진행 중 / 완료)를 만들어 Issue를 끌어다 관리할 수 있습니다.

---

## 12. 저장소 관리자(팀장)가 할 일

### 12-1. 저장소 만들기

1. GitHub 오른쪽 위 **+ → New repository**
2. 이름 (영어, 하이픈 사용: `team-project-app`)
3. **Private**(팀원만) / **Public**(누구나 보기) 선택 — 과제·팀 프로젝트는 보통 Private
4. **Add a README file** 체크, **.gitignore** 템플릿 선택
5. **Create repository**

### 12-2. 팀원 초대

`Settings → Collaborators → Add people` → 팀원 username 입력 → 팀원이 메일에서 수락

### 12-3. main 브랜치 보호 (강력 추천)

실수로 main에 직접 push 하거나 리뷰 없이 합치는 것을 막아 줍니다.

`Settings → Branches → Add branch protection rule` (또는 `Rules → Rulesets`)
- Branch name pattern: `main`
- ✅ **Require a pull request before merging**
  - ✅ Require approvals: `1`
- ✅ **Do not allow force pushes** / **Block force pushes**
- ✅ (선택) Do not allow deletions

> ⚠️ 무료 계정의 **Private** 저장소는 일부 보호 기능이 제한될 수 있습니다. 그 경우 "main에 직접 push 금지"를 **팀 규칙**으로 정해 지키세요.

### 12-4. README 작성

저장소 첫 화면에 보이는 설명서입니다. 최소한 다음은 적어 두세요.
- 프로젝트 소개
- 실행 방법 (필요한 프로그램, 설치 명령, 실행 명령)
- 팀원과 역할
- 팀 규칙 (17절 내용)

---

## 13. 절대 하면 안 되는 것 / 주의할 점

### 🚫 절대 금지

1. **비밀번호, API 키, 토큰, 개인정보를 커밋하지 마세요.**
   - Public 저장소에 올라간 키는 **몇 분 안에** 자동 수집 봇에게 털립니다.
   - 커밋을 지워도 **기록(history)에 남습니다.** 실수로 올렸다면 → **즉시 해당 키를 폐기·재발급**하고 팀장에게 알리세요. 삭제만으로는 부족합니다.
   - 키는 `.env` 파일에 두고 `.gitignore`에 등록, 팀원끼리는 별도로(카톡 등) 전달
2. **`git push --force` (강제 push) 금지** — 특히 `main`이나 남과 같이 쓰는 브랜치에서는 절대 금지. 다른 사람의 작업이 통째로 사라질 수 있습니다.
3. **`main`에 직접 커밋·push 금지** — 항상 브랜치 → PR
4. **`.git` 폴더 삭제·수정 금지**
5. **남의 브랜치에 허락 없이 push 금지**

### ⚠️ 주의

- **큰 파일**: GitHub는 파일당 **100MB** 넘는 파일을 거부합니다 (50MB부터 경고). 영상·대용량 데이터·빌드 결과물은 올리지 마세요. 꼭 필요하면 **Git LFS**를 팀장과 상의.
- **바이너리 파일**(이미지, `.psd`, `.unity` 씬, 엑셀 등)은 충돌 시 **합칠 수 없습니다.** 한쪽을 골라야 하므로, 같은 파일을 동시에 고치지 않도록 미리 말하세요.
- **작업 전 pull, 작업 후 push** — 하루 이상 push 안 하고 묵히지 않기. 내 컴퓨터가 고장나면 작업이 날아갑니다.
- **에러 메시지를 무시하지 말고 읽으세요.** Git은 대부분 해결 방법(`hint:`)까지 알려 줍니다.
- **모르는 명령어를 인터넷에서 복사해 실행하지 마세요.** 특히 `reset --hard`, `push --force`, `clean -fd`, `rebase`는 작업을 지울 수 있습니다. 모르면 팀원에게 먼저 물어보세요.
- **Public 저장소**라면 과제 표절 문제가 생길 수 있으니 학교 규정 확인
- 파일 이름은 **대소문자만 다른 이름**(`Login.java` vs `login.java`)을 피하세요. Windows/Mac은 같은 파일로 보고, Linux는 다른 파일로 봐서 꼬입니다.
- 파일·폴더 이름에 한글, 공백 대신 영어와 `-`, `_` 사용 권장

---

## 14. 실수했을 때 되돌리기

> 되돌리기 전에 **`git status`로 현재 상태부터 확인**하세요. 겁나면 폴더를 통째로 다른 곳에 복사(백업)해 두고 시도해도 됩니다.

| 상황 | 해결 |
|---|---|
| 파일 수정을 취소하고 마지막 커밋 상태로 | `git restore 파일이름` |
| `add` 한 걸 취소 (수정 내용은 유지) | `git restore --staged 파일이름` |
| 방금 한 커밋 메시지 수정 (**push 전**) | `git commit --amend -m "새 메시지"` |
| 방금 한 커밋 취소, 수정 내용은 유지 (**push 전**) | `git reset --soft HEAD~1` |
| 이미 push 한 커밋을 되돌리기 | `git revert 커밋ID` (되돌리는 새 커밋 생성, 안전) |
| main에서 실수로 작업함 (아직 커밋 전) | `git switch -c 새브랜치` → 수정 내용이 그대로 옮겨짐 |
| 브랜치를 옮겨야 하는데 수정 중인 게 있음 | `git stash` → 이동 → 돌아와서 `git stash pop` |
| 과거 기록 보기 | `git log --oneline --graph` (커밋ID는 앞 7자리만 써도 됨) |

### ⚠️ 핵심 원칙

- **push 하기 전**: `amend`, `reset` 써도 괜찮음 (나만 가진 기록)
- **push 한 후**: `revert`만 사용. `reset` + `push --force`로 기록을 지우면 팀원 저장소가 꼬입니다.
- `git reset --hard`는 **수정 내용을 영구 삭제**합니다. 정말 필요할 때만, 뜻을 알고 쓰세요.

---

## 15. 자주 겪는 문제와 해결

### ❓ `! [rejected] ... (fetch first)` 또는 `Updates were rejected`
→ GitHub에 내가 안 받은 새 커밋이 있음. 먼저 받고 다시 올리기.
```bash
git pull
# (충돌 나면 9절)
git push
```

### ❓ `fatal: not a git repository`
→ 저장소 폴더가 아닌 곳에서 명령을 실행함. `cd`로 clone 한 폴더 안으로 이동.

### ❓ `Permission denied` / `403`
→ 저장소 초대를 수락하지 않았거나, 다른 GitHub 계정으로 로그인됨.
   초대 수락 확인 → Windows는 `제어판 → 자격 증명 관리자 → Windows 자격 증명`에서 `git:https://github.com` 항목 삭제 후 다시 로그인.

### ❓ `Your local changes would be overwritten by merge/checkout`
→ 커밋 안 한 수정이 있어서 pull/브랜치 이동이 막힘. 커밋하거나 `git stash` 후 다시 시도.

### ❓ `There is no tracking information for the current branch`
→ 이 브랜치를 아직 GitHub에 연결하지 않음.
```bash
git push -u origin 브랜치이름
```

### ❓ pull 했더니 이상한 편집기(Vim) 화면이 뜸
→ merge 커밋 메시지를 쓰라는 화면. 그냥 나가려면 `Esc` 누르고 `:wq` 입력 후 Enter.
   (앞으로 VS Code를 쓰려면: `git config --global core.editor "code --wait"`)

### ❓ `hint: You have divergent branches and need to specify how to reconcile them`
→ pull 방식을 정하라는 뜻. 초보 팀은 merge 방식 추천:
```bash
git config --global pull.rebase false
git pull
```

### ❓ `detached HEAD` 상태라고 나옴
→ 브랜치가 아닌 특정 커밋을 보고 있는 상태. `git switch main`(또는 작업 브랜치)으로 돌아가기.
   그 상태에서 작업한 게 있다면 `git switch -c 새브랜치`로 먼저 살려두기.

### ❓ 파일을 안 고쳤는데 전체가 바뀐 걸로 나옴
→ 줄바꿈(CRLF/LF) 문제일 가능성이 큼. `git config --global core.autocrlf true` (Windows) 설정 후 팀원끼리 에디터 설정 통일.

### ❓ 한글 파일명이 `\354\225\210...` 처럼 깨져 보임
```bash
git config --global core.quotepath false
```

---

## 16. 명령어 요약표

### 처음 한 번
```bash
git config --global user.name "이름"
git config --global user.email "이메일"
git clone 저장소주소
```

### 매일
```bash
git switch main && git pull          # 최신화
git switch -c feature/작업이름        # 브랜치 생성
git status                           # 상태 확인 (수시로!)
git diff                             # 변경 내용 보기
git add 파일  /  git add .            # 커밋할 파일 담기
git commit -m "메시지"                # 커밋
git push -u origin feature/작업이름   # 첫 push
git push                             # 이후 push
```

### 확인
```bash
git log --oneline --graph --all      # 기록 그래프
git branch -a                        # 브랜치 목록
git remote -v                        # 연결된 GitHub 주소
```

### 되돌리기
```bash
git restore 파일                      # 수정 취소
git restore --staged 파일             # add 취소
git stash / git stash pop            # 임시 보관 / 꺼내기
git revert 커밋ID                     # push 한 커밋 되돌리기 (안전)
git merge --abort                    # 충돌 난 merge 포기
```

### 🚨 위험 (뜻을 모르면 쓰지 말 것)
```bash
git push --force          # 원격 기록 덮어쓰기
git reset --hard          # 수정 내용 영구 삭제
git clean -fd             # 추적 안 되는 파일 영구 삭제
git rebase                # 기록 재작성
```

---

## 17. 우리 팀 규칙 (예시)

> 팀에서 상의해서 고쳐 쓰세요. 정한 규칙은 README에도 적어 두세요.

1. `main`에 직접 push 하지 않는다. 모든 작업은 브랜치 → PR → 리뷰 1명 승인 → merge
2. 브랜치 이름: `feature/`, `fix/`, `docs/` + 영어 소문자-하이픈
3. 커밋 메시지는 한국어로, 무엇을 했는지 알 수 있게 쓴다 (`feat: 로그인 화면 추가`)
4. 작업 시작 전 `main` pull, 하루 작업이 끝나면 반드시 push
5. PR merge 방식은 **Squash and merge**로 통일
6. PR 리뷰 요청을 받으면 **24시간 안에** 확인
7. 비밀 정보는 `.env`에 두고 절대 커밋하지 않는다
8. 같은 파일을 크게 고쳐야 할 땐 단톡방에 먼저 공유한다
9. 할 일은 Issue로 만들고 담당자를 지정한다
10. 모르는 게 있으면 혼자 이것저것 실행하지 말고 먼저 물어본다 🙂

---

## 부록: 더 공부하고 싶다면

- GitHub 공식 입문: https://docs.github.com/ko/get-started
- 브랜치를 그림으로 연습: https://learngitbranching.js.org/?locale=ko
- Pro Git 책 (한국어, 무료): https://git-scm.com/book/ko/v2
