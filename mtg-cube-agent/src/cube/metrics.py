"""
Archetype tagging, redundancy detection, and power-band heuristics.

Used by the analyzer to extend the report with archetype support and possible cuts.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from .params import load_archetypes

if TYPE_CHECKING:
    from src.data.models import Card


def _keyword_matches(text: str, keyword: str) -> bool:
    """
    keyword is from YAML: "o:first strike" or "t:elf" or "o:put.*graveyard".
    Strip o:/t: prefix; if remainder contains ".*" use regex, else substring (case-insensitive).
    """
    if not text:
        return False
    text = text.lower()
    if keyword.startswith("o:"):
        pattern = keyword[2:].strip()
    elif keyword.startswith("t:"):
        pattern = keyword[2:].strip()
    else:
        pattern = keyword.strip()
    if not pattern:
        return False
    if ".*" in pattern or "." in pattern and not pattern.endswith("."):
        try:
            return bool(re.search(pattern, text, re.IGNORECASE))
        except re.error:
            return pattern.lower() in text
    return pattern.lower() in text


def tag_card_with_archetypes(card: Card, archetypes: list[dict]) -> list[str]:
    """
    Return list of archetype ids that this card supports (enabler or payoff keyword match).
    """
    oracle = (card.oracle_text or "").lower()
    type_line = (card.type_line or "").lower()
    combined = f"{type_line} {oracle}"
    matched: list[str] = []
    for arch in archetypes:
        if not isinstance(arch, dict) or "id" not in arch:
            continue
        aid = arch["id"]
        for kw in arch.get("enabler_keywords") or []:
            if _keyword_matches(combined, kw) or _keyword_matches(oracle, kw):
                matched.append(aid)
                break
        if aid in matched:
            continue
        for kw in arch.get("payoff_keywords") or []:
            if _keyword_matches(combined, kw) or _keyword_matches(oracle, kw):
                matched.append(aid)
                break
    return matched


def compute_archetype_support(
    cards: list[Card],
    archetypes: list[dict] | None = None,
    config_dir: Path | None = None,
) -> tuple[dict[str, int], dict[str, list[str]]]:
    """
    Returns (archetype_id -> count, card_name -> list of archetype_ids).
    """
    if archetypes is None:
        archetypes = load_archetypes(config_dir)
    counts: dict[str, int] = {}
    card_tags: dict[str, list[str]] = {}
    for a in archetypes:
        if isinstance(a, dict) and "id" in a:
            counts[a["id"]] = 0
    for c in cards:
        tags = tag_card_with_archetypes(c, archetypes)
        card_tags[c.name] = tags
        for aid in tags:
            counts[aid] = counts.get(aid, 0) + 1
    return counts, card_tags


def _broad_type(type_line: str) -> str:
    """Creature, Land, Instant, Sorcery, Artifact, Enchantment, Planeswalker, Other."""
    t = type_line.lower()
    if "creature" in t:
        return "Creature"
    if "land" in t:
        return "Land"
    if "instant" in t:
        return "Instant"
    if "sorcery" in t:
        return "Sorcery"
    if "artifact" in t:
        return "Artifact"
    if "enchantment" in t:
        return "Enchantment"
    if "planeswalker" in t:
        return "Planeswalker"
    return "Other"


def _color_key(identity: list[str]) -> str:
    """Canonical key for color identity for grouping."""
    return "".join(sorted(x.upper() for x in identity)) if identity else "C"


def find_redundancy(cards: list[Card], min_group_size: int = 3) -> list[dict]:
    """
    Find groups of cards that are similar (same broad type, same CMC, same color identity).
    Returns list of { "cards": [names], "reason": "same CMC/type/color" }.
    """
    groups: dict[tuple[str, int, str], list[str]] = {}
    for c in cards:
        key = (_broad_type(c.type_line), int(c.cmc or 0), _color_key(c.color_identity or []))
        groups.setdefault(key, []).append(c.name)
    result = []
    for (_typ, cmc, col), names in groups.items():
        if len(names) >= min_group_size:
            result.append({
                "cards": names,
                "reason": f"same type/CMC/color ({len(names)} cards at CMC {cmc})",
            })
    return result


def find_power_outliers(cards: list[Card], rarity_threshold_ratio: float = 0.15) -> list[dict]:
    """
    Flag cards that are rarity outliers (e.g. rare/mythic when most are common/uncommon).
    Returns list of { "card": name, "reason": str }.
    """
    rarities = [c.rarity.lower() for c in cards if c.rarity]
    if not rarities:
        return []
    common_or_uncommon = sum(1 for r in rarities if r in ("common", "uncommon"))
    ratio = common_or_uncommon / len(rarities)
    if ratio < (1 - rarity_threshold_ratio):
        return []
    # Cube is mostly common/uncommon; flag rare/mythic
    result = []
    for c in cards:
        r = (c.rarity or "").lower()
        if r in ("rare", "mythic"):
            result.append({"card": c.name, "reason": f"rarity outlier ({r}) in a mostly common/uncommon cube"})
    return result


def suggest_possible_cuts(
    cards: list[Card],
    card_tags: dict[str, list[str]],
    redundancy_groups: list[dict],
    power_outliers: list[dict],
) -> list[dict]:
    """
    Suggest cards that could be cut: rarity outliers, redundancy (extra in group),
    or cards that support no tagged archetype.
    Returns list of { "card": name, "reason": str }.
    """
    cuts = []
    seen = set()

    for o in power_outliers:
        cuts.append({"card": o["card"], "reason": o["reason"]})
        seen.add(o["card"])

    for grp in redundancy_groups:
        names = grp["cards"]
        for n in names[1:]:
            if n not in seen:
                cuts.append({"card": n, "reason": f"redundant: {grp['reason']}"})
                seen.add(n)

    for c in cards:
        if c.name in seen:
            continue
        if not card_tags.get(c.name):
            cuts.append({"card": c.name, "reason": "supports no tagged archetypes"})
    return cuts[:80]
