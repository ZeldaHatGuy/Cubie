"""
Design mode: generate a cube list from parameters via Scryfall search and slot filling.

Uses DesignParams (rarity, time period, size) to query Scryfall, then fills slots
by curve and type to produce a balanced list.
"""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from .params import DesignParams

if TYPE_CHECKING:
    from src.data.models import Card, CubeList
    from src.data.scryfall import ScryfallClient

# CMC bucket for 7+
DESIGN_CMC_MAX = 6


def _slot_type(card: "Card") -> str:
    """Land, Creature, or Other for slot allocation."""
    t = (card.type_line or "").lower()
    if "land" in t:
        return "Land"
    if "creature" in t:
        return "Creature"
    return "Other"


def _cmc_bucket(cmc: float) -> int:
    """0..DESIGN_CMC_MAX; DESIGN_CMC_MAX = 6+."""
    c = int(cmc or 0)
    return min(c, DESIGN_CMC_MAX)


def slot_targets(size: int) -> list[tuple[str, int, int]]:
    """
    Return target (type_broad, cmc_bucket, count) for a cube of given size.
    type_broad: Land, Creature, Other. cmc_bucket: 0..6 (6 = 6+). Land uses cmc_bucket 0.
    Approximate: 15% lands, 40% creatures (curve weighted 2–4), 45% other.
    """
    n_land = max(0, int(size * 0.15))
    n_creature = max(0, int(size * 0.40))
    n_other = max(0, size - n_land - n_creature)
    targets: list[tuple[str, int, int]] = []
    targets.append(("Land", 0, n_land))
    # Creature curve: more at 2–4
    for cmc, pct in [(0, 0.02), (1, 0.12), (2, 0.20), (3, 0.22), (4, 0.18), (5, 0.14), (6, 0.12)]:
        targets.append(("Creature", cmc, max(0, int(n_creature * pct))))
    for cmc, pct in [(0, 0.05), (1, 0.15), (2, 0.22), (3, 0.22), (4, 0.18), (5, 0.12), (6, 0.06)]:
        targets.append(("Other", cmc, max(0, int(n_other * pct))))
    return targets


def fill_slots(pool: list["Card"], size: int, rng: random.Random | None = None) -> list["Card"]:
    """
    From a pool of cards (singleton by name), fill up to `size` slots by type and CMC targets.
    Returns list of Card, each at most once. Uses slot_targets(size); if pool is exhausted
    before size is reached, returns what we have.
    """
    rng = rng or random.Random()
    # Dedupe pool by name (keep first)
    seen_names: set[str] = set()
    unique_pool: list[Card] = []
    for c in pool:
        key = c.name.strip().lower()
        if key not in seen_names:
            seen_names.add(key)
            unique_pool.append(c)
    # Partition by (type, cmc)
    by_slot: dict[tuple[str, int], list[Card]] = {}
    for c in unique_pool:
        st = _slot_type(c)
        if st == "Land":
            bucket = 0
        else:
            bucket = _cmc_bucket(c.cmc or 0)
        key = (st, bucket)
        by_slot.setdefault(key, []).append(c)
    for key in by_slot:
        rng.shuffle(by_slot[key])
    result: list[Card] = []
    targets = slot_targets(size)
    for st, cmc, count in targets:
        key = (st, cmc)
        available = by_slot.get(key, [])
        take = min(count, len(available))
        for i in range(take):
            result.append(available[i])
        # Mark as used by removing from pool (we already copied refs into result)
        if key in by_slot:
            by_slot[key] = by_slot[key][take:]
    # If we're short, top up from remaining pool (any slot)
    remaining: list[Card] = []
    for cards in by_slot.values():
        remaining.extend(cards)
    used_names = {c.name.lower() for c in result}
    remaining = [c for c in remaining if c.name.lower() not in used_names]
    rng.shuffle(remaining)
    need = size - len(result)
    for i in range(min(need, len(remaining))):
        result.append(remaining[i])
    return result[:size]


def get_design_pool(params: DesignParams, client: "ScryfallClient") -> list["Card"]:
    """
    Fetch a pool of cards from Scryfall matching params (rarity, time period).
    Pool size is 2x params.size, capped at 2000.
    """
    q = params.to_scryfall_query()
    if not q:
        # No constraints: add a minimal filter to avoid returning entire database
        q = "game:paper"
    max_results = min(2000, max(params.size * 2, 500))
    return client.search_cards(q, max_results=max_results)


def design_cube(
    params: DesignParams,
    client: "ScryfallClient",
    seed: int | None = None,
) -> "CubeList":
    """
    Generate a cube list of size params.size from Scryfall results matching params.
    Returns CubeList(cards=[...], not_found=[]). If the pool is too small, the list
    may have fewer than params.size cards.
    """
    from src.data.models import CubeList as CL

    rng = random.Random(seed)
    pool = get_design_pool(params, client)
    cards = fill_slots(pool, params.size, rng=rng)
    return CL(cards=cards, not_found=[])
