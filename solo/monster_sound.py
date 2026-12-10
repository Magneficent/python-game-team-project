# 몬스터 소리 (assets/sounds/sfx/monster, 규칙은 그 폴더의 README.txt)
#[AI: ChatGPT] 시작
# main.py(UI)의 PreviewScene이 매 프레임 부름:
#   update(game, dt, gain) - game.events의 소리 이벤트 재생 + 몬스터 상태를 보고 공격음·신음·루프 재생
#   silence()              - 루프 소리 끄기 (일시정지, 상점, 결과 화면, 장면 바꿀 때)
# logic·monsters는 소리를 모르고 (종류, 동작, 위치) 이벤트만 남긴다. 위치가 None이면 거리와 상관없이 들림.
# 같은 소리의 변형(_1, _2, ...)은 무작위로 하나를 고름. 음높이 변화는 아직 넣지 않음
import logging
import random

import pygame

import config as S

# 종류 -> (폴더, 파일 이름 앞부분). 파일 = 앞부분_동작(_변형번호).wav
SOURCE = {
    "runner": ("zombie_basic", "base_melee"),
    "chaser": ("zombie_basic", "player_melee"),
    "tank": ("zombie_base_attack", "armored"),
    "breaker": ("zombie_player_attack", "charger"),
    "transport": ("zombie_base_attack", "transport"),
    "suicide": ("zombie_player_attack", "bomber"),
    "iron": ("boss/iron_crusher", "crusher"),
    "nest": ("boss/toxic_nest", "nest"),
    "split": ("boss/toxic_nest", "split"),
    "bullet": ("zombie_player_attack", "bullet"),
}
# 이름 규칙과 다른 것: (종류, 동작) -> (폴더, 파일 이름)
OVERRIDE = {
    ("tank", "hit"): ("zombie_base_attack", "armored_hit_metal"), #README: 장갑형은 금속 피격음 추천
    ("suicide", "fuse"): ("zombie_player_attack", "bomber_fuse_2s"),
    ("suicide", "explode"): ("zombie_player_attack", "bomber_explosion"),
    ("split", "fuse"): ("boss/toxic_nest", "split_fuse_2s"),
    ("split", "explode"): ("boss/toxic_nest", "split_explosion"),
    ("nest", "acid_telegraph"): ("boss/toxic_nest", "nest_acid_telegraph_2s"),
    ("split", "acid_telegraph"): ("boss/toxic_nest", "nest_acid_telegraph_2s"), #분열체 예고음은 따로 없음
    ("iron", "attack"): ("boss/iron_crusher", "crusher_punch"),
}
GROAN_KINDS = ("runner", "chaser", "tank", "breaker", "transport", "suicide", "nest")
ATTACK_KINDS = ("runner", "chaser", "tank", "breaker", "iron") #붙어서 때리는 모션이 있는 종류
# 루프: (종류, 동작, 그 상태인 몬스터가 있으면 재생). 루프마다 전용 채널 하나
LOOPS = [
    ("breaker", "charge_loop", lambda m: m.mode == "charge"),
    ("transport", "run_loop", lambda m: m.mode == "move"),
    ("suicide", "run_loop", lambda m: m.mode == "move"),
    ("tank", "footsteps_loop", lambda m: m.mode == "move"),
    ("iron", "footsteps_loop", lambda m: m.mode == "move"),
    ("iron", "charge_loop", lambda m: m.mode == "charge"),
    ("nest", "move_loop", lambda m: m.mode == "move"),
    ("split", "move_loop", lambda m: m.mode == "move"),
]
#[AI] 끝

# 효과음 안의 타격 시각을 새 애니메이션(zombies 폴더, README의 이벤트 프레임)에 맞춤
#   (종류, 동작) -> (화면에서 그 일이 보이는 시각, 효과음 안에서 그 소리가 나는 시각) 초
#   앞이 크면 재생을 그만큼 미루고, 뒤가 크면 파일 앞부분을 그만큼 건너뛰고 재생
def _hit(d):
    #공격 모션에서 (마지막) 타격 프레임이 보이는 시각. 피해도 이 프레임에 들어감 (config hit_frames)
    return d["hit_frames"][-1] / S.ATTACK["frames"] * S.ATTACK["every"]


SYNC = {
    ("runner", "attack"): (_hit(S.MONSTERS["runner"]), 0.48), #두 손 내려치기
    ("chaser", "attack"): (_hit(S.MONSTERS["chaser"]), 0.48), #물기에 맞춤 (할퀴기는 약 0.05초 차이)
    ("tank", "attack"): (_hit(S.MONSTERS["tank"]), 0.52), #훅 펀치
    ("breaker", "attack"): (_hit(S.MONSTERS["breaker"]), 0.5), #펀치
    ("iron", "attack"): (_hit(S.IRON), 0.5), #근접 펀치
    ("transport", "burst"): (4 / 8 * S.EFFECT_TIME["death"], 0.55), #사망 모션 8프레임 중 4에서 터짐
    ("transport", "burst_short"): (4 / 8 * S.EFFECT_TIME["death"], 0.49),
    ("nest", "split"): (5 / 8 * S.EFFECT_TIME["nest_death"], 1.3), #사망 모션 5에서 갈라짐 (모션 시간을 소리에 맞춰 둠)
    ("iron", "death"): (7 / 8 * S.EFFECT_TIME["boss_death"], 1.2), #쓰러지는 쿵 = 사망 모션 마지막 프레임
}
#미리 틀어야 하는 소리 (몬스터 상태를 보고 그 일이 일어나기 전에 재생)
TELEGRAPH_LEN = 1.5 #crusher_charge_telegraph: 1.5초 뒤 돌진 -> 예고가 끝날 때 끝나도록 (평소 0.5초 늦게, 광폭화는 바로)
SUMMON_LEAD = 0.9 #nest_summon: 0.8~1.0초에 튀어나옴 -> 실제 소환보다 0.9초 먼저

_sounds = {} #(종류, 동작, 건너뛸 초) -> [Sound, ...] (파일이 없으면 빈 리스트)
_pending = [] #미뤄 둔 소리: (재생할 시각, Sound, 음량)
#[AI: ChatGPT] 시작
_last = {} #(종류, 동작) -> 마지막 재생 시각 (게임 시간, 초)
_seen = {} #id(몬스터) -> {"mode", "t", "cycle", "groan", "summon"} 지난 프레임 상태 (공격음·신음·미리 틀 소리)
_last_groan = -100.0
_clock = 0.0 #게임 시간 (update의 dt를 더함. 멈춘 동안은 흐르지 않음)
_ready = False


def _init():
    #믹서가 켜져 있으면 채널을 늘리고 루프용 채널을 따로 잡아 둠
    global _ready
    if not pygame.mixer.get_init():
        return False
    if not _ready:
        cfg = S.MONSTER_SOUND
        pygame.mixer.set_num_channels(max(pygame.mixer.get_num_channels(), cfg["channels"]))
        pygame.mixer.set_reserved(len(LOOPS)) #0 ~ len(LOOPS)-1번 채널은 루프 전용 (UI 효과음이 쓰지 않음)
        _ready = True
    return True
#[AI] 끝


def _trim(snd, skip):
    #앞의 skip초를 잘라낸 소리
    freq, size, channels = pygame.mixer.get_init()
    step = abs(size) // 8 * channels
    raw = snd.get_raw()
    out = pygame.mixer.Sound(buffer=raw[min(len(raw), int(skip * freq) * step):])
    out.set_volume(snd.get_volume())
    return out


def sounds(kind, action, skip=0.0):
    #(종류, 동작)의 변형 파일들. 처음 한 번만 읽음. skip이 있으면 앞부분을 자른 것
    if skip > 0:
        key = (kind, action, round(skip, 3))
        if key not in _sounds:
            _sounds[key] = [_trim(snd, skip) for snd in sounds(kind, action)]
        return _sounds[key]
    #[AI: ChatGPT] 시작
    key = (kind, action)
    if key not in _sounds:
        folder, name = OVERRIDE.get(key) or (SOURCE[kind][0], f"{SOURCE[kind][1]}_{action}")
        root = S.MONSTER_SOUNDS / folder
        paths = [root / f"{name}.wav"]
        if not paths[0].is_file():
            paths = []
            while (root / f"{name}_{len(paths) + 1}.wav").is_file():
                paths.append(root / f"{name}_{len(paths) + 1}.wav")
        out = []
        for p in paths:
            try:
                snd = pygame.mixer.Sound(str(p))
                snd.set_volume(S.MONSTER_SOUND["volume"])
                out.append(snd)
            except (OSError, pygame.error) as error:
                logging.warning("몬스터 효과음 로드 실패 (%s): %s", p, error)
        if not out:
            logging.warning("몬스터 효과음 없음: %s/%s", folder, name)
        _sounds[key] = out
    return _sounds[key]


def hear(game, pos):
    #플레이어에게 들리는 정도 0~1 (가까우면 1, 멀면 0)
    if pos is None:
        return 1.0
    cfg = S.MONSTER_SOUND
    d = game.player.pos.distance_to(pos)
    return min(1.0, max(0.0, (cfg["far"] - d) / (cfg["far"] - cfg["near"])))


def play(game, kind, action, pos, gain):
    #한 번 재생. 안 들리거나, 같은 소리를 방금 틀었으면 건너뜀
    volume = hear(game, pos) * gain
    if volume <= 0:
        return
    key = (kind, action)
    gap = S.MONSTER_SOUND["attack_gap" if action == "attack" else "repeat_gap"]
    if _clock - _last.get(key, -100.0) < gap:
        return
    #[AI] 끝
    see, hit = SYNC.get(key, (0.0, 0.0))
    choices = sounds(kind, action, max(0.0, hit - see))
    #[AI: ChatGPT] 시작
    if not choices:
        return
    #[AI] 끝
    _last[key] = _clock
    if see > hit: #타격이 화면보다 먼저 들리면 늦게 틀기
        _pending.append((_clock + see - hit, random.choice(choices), volume))
    else:
        _start(random.choice(choices), volume)


def _start(snd, volume):
    channel = snd.play()
    #[AI: ChatGPT] 시작
    if channel is not None:
        channel.set_volume(volume)


def update(game, dt, gain):
    #매 프레임: 이벤트 소리 -> 공격음·신음 -> 루프
    global _last_groan, _clock
    if not _init():
        return
    _clock += dt
    #[AI] 끝
    for item in [x for x in _pending if x[0] <= _clock]:
        _pending.remove(item)
        _start(item[1], item[2])
    #[AI: ChatGPT] 시작
    for kind, action, pos in game.events:
        play(game, kind, action, pos, gain)
    cfg = S.MONSTER_SOUND
    alive = {}
    for m in game.monsters:
    #[AI] 끝
        st = _seen.get(id(m)) or {"mode": None, "t": 0.0, "cycle": -1, "summon": 0.0,
                                  "groan": random.uniform(*cfg["groan_every"])}
        #[AI: ChatGPT] 시작
        alive[id(m)] = st
        #공격음: 공격 모션이 시작될 때와 모션이 한 바퀴 돌 때마다
        if m.kind in ATTACK_KINDS and m.mode == "attack":
            cycle = int(m.mode_t / cfg["attack_every"])
            if st["mode"] != "attack" or cycle != st["cycle"] or m.mode_t < st["t"]: #새로 휘두르기 시작
                play(game, m.kind, "attack", m.pos, gain)
            st["cycle"] = cycle
        #신음: 걷는 동안 몬스터마다 몇 초에 한 번, 여러 마리가 겹치지 않게
        if m.kind in GROAN_KINDS and m.mode == "move":
            st["groan"] -= dt
            if st["groan"] <= 0 and _clock - _last_groan >= cfg["groan_gap"] and hear(game, m.pos) > 0:
                play(game, m.kind, "groan", m.pos, gain)
                _last_groan = _clock
                st["groan"] = random.uniform(*cfg["groan_every"])
        #[AI] 끝
        #철갑 파쇄자 돌진 예고음: 예고가 끝나는 순간(돌진 시작)에 소리도 끝나도록
        if m.kind == "iron" and m.mode == "warn":
            at = max(0.0, m.warn_time() - TELEGRAPH_LEN)
            if (st["mode"] != "warn" and m.mode_t >= at) or (st["mode"] == "warn" and st["t"] < at <= m.mode_t):
                play(game, "iron", "charge_telegraph", m.pos, gain)
        #둥지 소환음: 자폭병이 튀어나오는 순간보다 SUMMON_LEAD초 먼저 (소환 수 제한에 걸리면 틀지 않음)
        if m.kind == "nest" and m.mode == "move":
            at = m.d["summon_every"] - SUMMON_LEAD
            alive_summons = sum(1 for x in m.summons if not x.dead)
            if st["summon"] < at <= m.summon_t and alive_summons <= m.d["summon_cap"] - m.d["summon_count"]:
                play(game, "nest", "summon", m.pos, gain)
        st["mode"], st["t"] = m.mode, m.mode_t
        st["summon"] = getattr(m, "summon_t", 0.0)
    #[AI: ChatGPT] 시작
    _seen.clear()
    _seen.update(alive)
    #루프: 그 상태인 몬스터 중 가장 가까운 것의 거리로 음량
    for i, (kind, action, active) in enumerate(LOOPS):
        volume = max((hear(game, m.pos) for m in game.monsters if m.kind == kind and active(m)), default=0) * gain
        channel = pygame.mixer.Channel(i)
        choices = sounds(kind, action)
        if volume <= 0 or not choices:
            channel.stop()
            continue
        if channel.get_sound() is not choices[0]:
            channel.play(choices[0], loops=-1)
        channel.set_volume(volume)


def silence():
    #루프 소리를 모두 끔 (다시 update가 불리면 필요한 루프만 다시 켜짐)
    if not pygame.mixer.get_init() or not _ready:
        return
    for i in range(len(LOOPS)):
        pygame.mixer.Channel(i).stop()
    #[AI] 끝
    _pending.clear()
