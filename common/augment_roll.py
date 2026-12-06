#스타일 정리(2026-12-07): 주석은 #에 붙여 한 줄로, f-string은 format으로 바꿈
#로컬 플레이와 서버가 공유하는 증강 추첨 규칙

from random import choice


def draw_card(catalog, candidates):
    #후보 중 카드 한 장을 같은 확률로 뽑습니다
    return choice(candidates) if candidates else None


def reroll_card(catalog, offers, index, pool=None):
    #다른 카드의 분류와 지금 보이는 카드 ID를 제외한 후보를 다시 뽑습니다
    pool = catalog["choices"] if pool is None else pool
    excluded = {card["category"] for i, card in enumerate(offers) if i != index} #offers = 카드 목록
    shown = {card["id"] for card in offers} #같은 카드가 두 장 보이지 않게
    candidates = [card for card in pool if card["id"] not in shown and card["category"] not in excluded]
    if not candidates:
        candidates = [card for card in pool if card["id"] not in shown]
    return draw_card(catalog, candidates)
