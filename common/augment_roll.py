"""로컬 플레이와 서버가 공유하는 증강 추첨 규칙."""

from random import choice


def draw_card(catalog, candidates):
    """후보 중 카드 한 장을 같은 확률로 뽑습니다. 후보가 없으면 None.
    [수정] 증강 등급을 없앰 → 등급 가중치 없이 카드만 돌려줌 (예전에는 (카드, 등급) 튜플)"""
    return choice(candidates) if candidates else None


def reroll_card(catalog, offers, index, pool=None):
    """다른 카드의 분류와 지금 보이는 카드 ID를 제외한 후보를 다시 뽑습니다.
    [4주차] pool = 이 플레이어가 받을 수 있는 카드(내 직업 + 공통, 이미 고른 것 제외).
    분류가 겹치지 않는 후보가 없으면 분류가 겹쳐도 되는 후보로 다시 찾습니다."""
    pool = catalog["choices"] if pool is None else pool
    excluded = {card["category"] for i, card in enumerate(offers) if i != index}  # [수정] offers = 카드 목록
    shown = {card["id"] for card in offers}  # [4주차] 같은 카드가 두 장 보이지 않게
    candidates = [card for card in pool if card["id"] not in shown and card["category"] not in excluded]
    if not candidates:
        candidates = [card for card in pool if card["id"] not in shown]
    return draw_card(catalog, candidates)
