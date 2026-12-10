# 2026-12-11 AI 표시 정리, 웨이브마다 돌 다시 생기기

## 무엇을, 왜
- **AI 표시를 작성 도구별로 구분** (사용자 지시)
  - 팀원이 단 `#ai 시작`/`#ai시작` ~ `#ai 끝`/`#ai끝` → `#[AI: ChatGPT] 시작` ~ `#[AI] 끝` (Claude가 작성하지 않은 AI 구간)
  - Claude가 작성한 곳은 기존대로 `#[AI: Claude] 시작` ~ `#[AI] 끝`
  - ChatGPT 구간(PreviewScene 전체) 안에서 Claude가 고친 두 줄(`values`의 hp·max_hp를 직업 생성 함수의 health로, gold를 START_GOLD로)에 `#[AI: Claude]` 표시를 따로 붙임
- **돌이 웨이브마다 다시 생김**: PreviewScene이 돌을 마지막으로 채운 웨이브 번호(`stone_wave`)를 기억하고, `game.wave`가 바뀌면 `self.stones`를 `PREVIEW_STONE_CELLS`로 다시 채움 (logic은 주석만)

## 바뀐 파일
- solo/main.py, solo/logic.py, solo/config.py, solo/monsters.py, solo/monster_draw.py, solo/monster_sound.py

## 확인
- 8개 파일 문법 검사 통과, AI 표시 짝 모두 맞음 (Claude 96, ChatGPT 175 구간)
- 돌: 4칸 → 3개 주움 → 웨이브 1 시작 4칸 → 1개 주움 → 쉬는 시간 그대로 → 웨이브 2 시작 4칸
- 4직업 10초 자동 진행 오류 없음
- AI 사용량(config·logic·main, 빈 줄 제외 4379줄): AI 3105줄 70.9% = Claude 873줄 19.9% + ChatGPT만 2232줄 51.0%

## 남은 일
- exe 다시 빌드 (release는 저장소에 올리지 않음)
