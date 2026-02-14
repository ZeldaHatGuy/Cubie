"""Tests for archetype tagging, redundancy, and possible cuts."""

from src.data.models import Card
from src.cube.metrics import (
    tag_card_with_archetypes,
    compute_archetype_support,
    find_redundancy,
    find_power_outliers,
    suggest_possible_cuts,
    _keyword_matches,
)


def _card(
    name: str,
    cmc: float = 0,
    color_identity: list[str] | None = None,
    type_line: str = "",
    oracle_text: str = "",
    rarity: str = "",
) -> Card:
    return Card(
        name=name,
        scryfall_id=name,
        cmc=cmc,
        color_identity=color_identity or [],
        type_line=type_line,
        oracle_text=oracle_text or None,
        rarity=rarity or "",
    )


def test_keyword_matches() -> None:
    assert _keyword_matches("First strike", "o:first strike") is True
    assert _keyword_matches("no first strike", "o:first strike") is True
    assert _keyword_matches("draw a card", "o:draw") is True
    assert _keyword_matches("Creature — Elf", "t:elf") is True
    assert _keyword_matches("Instant", "t:elf") is False


def test_tag_card_reanimator() -> None:
    archetypes = [
        {
            "id": "reanimator",
            "enabler_keywords": ["o:discard", "o:mill"],
            "payoff_keywords": ["o:from.*graveyard.*battlefield"],
        },
    ]
    c = _card("Reanimate", oracle_text="Put target creature card from a graveyard onto the battlefield.")
    tags = tag_card_with_archetypes(c, archetypes)
    assert "reanimator" in tags


def test_tag_card_elf() -> None:
    archetypes = [{"id": "tribal_elves", "enabler_keywords": ["t:elf"], "payoff_keywords": []}]
    c = _card("Llanowar Elves", type_line="Creature — Elf Druid", oracle_text="Tap: Add G.")
    tags = tag_card_with_archetypes(c, archetypes)
    assert "tribal_elves" in tags


def test_compute_archetype_support() -> None:
    archetypes = [{"id": "a1", "enabler_keywords": ["o:haste"], "payoff_keywords": []}]
    cards = [
        _card("Bolt", oracle_text="Deal 3 damage"),
        _card("Hasty", oracle_text="Haste. Attack."),
        _card("Other", oracle_text="Haste. First strike."),
    ]
    counts, card_tags = compute_archetype_support(cards, archetypes=archetypes)
    assert counts.get("a1") == 2
    assert "a1" in card_tags["Hasty"]
    assert "a1" in card_tags["Other"]
    assert "a1" not in card_tags["Bolt"]


def test_find_redundancy() -> None:
    cards = [
        _card("C1", 2, ["R"], "Creature"),
        _card("C2", 2, ["R"], "Creature"),
        _card("C3", 2, ["R"], "Creature"),
        _card("L1", 0, [], "Land"),
    ]
    groups = find_redundancy(cards, min_group_size=3)
    assert len(groups) == 1
    assert set(groups[0]["cards"]) == {"C1", "C2", "C3"}


def test_find_redundancy_small_group() -> None:
    cards = [_card("A", 1, ["W"], "Instant"), _card("B", 1, ["W"], "Instant")]
    assert find_redundancy(cards, min_group_size=3) == []


def test_find_power_outliers() -> None:
    cards = [
        _card("Common1", rarity="common"),
        _card("Common2", rarity="common"),
        _card("Rare1", rarity="rare"),
    ]
    outliers = find_power_outliers(cards, rarity_threshold_ratio=0.2)
    assert len(outliers) == 1
    assert outliers[0]["card"] == "Rare1"
    assert "rare" in outliers[0]["reason"].lower()


def test_find_power_outliers_no_outliers_when_mixed() -> None:
    cards = [_card("R1", rarity="rare"), _card("R2", rarity="rare")]
    outliers = find_power_outliers(cards)
    assert len(outliers) == 0


def test_suggest_possible_cuts() -> None:
    cards = [
        _card("Redundant1", 2, ["U"], "Instant"),
        _card("Redundant2", 2, ["U"], "Instant"),
        _card("Redundant3", 2, ["U"], "Instant"),
        _card("NoArchetype", 1, ["R"], "Instant", oracle_text="Deal 1 damage"),
    ]
    _, card_tags = compute_archetype_support(cards, archetypes=[])
    redundancy = find_redundancy(cards, min_group_size=3)
    outliers = find_power_outliers(cards)
    cuts = suggest_possible_cuts(cards, card_tags, redundancy, outliers)
    cut_cards = {c["card"] for c in cuts}
    assert "NoArchetype" in cut_cards
    assert "Redundant2" in cut_cards or "Redundant3" in cut_cards
