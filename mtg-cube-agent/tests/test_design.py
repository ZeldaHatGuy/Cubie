"""Tests for design mode: slot targets, fill_slots, design_cube."""

from unittest.mock import MagicMock

from src.data.models import Card, CubeList
from src.data.scryfall import ScryfallClient
from src.cube.params import DesignParams, build_design_params
from src.cube.design import slot_targets, fill_slots, get_design_pool, design_cube


def _card(name: str, cmc: float = 0, type_line: str = "", color_identity: list[str] | None = None) -> Card:
    return Card(
        name=name,
        scryfall_id=name,
        cmc=cmc,
        type_line=type_line,
        color_identity=color_identity or [],
    )


def test_slot_targets_360() -> None:
    targets = slot_targets(360)
    total = sum(t[2] for t in targets)
    assert total >= 350
    assert total <= 380
    land_count = next(t[2] for t in targets if t[0] == "Land")
    assert 40 <= land_count <= 60


def test_slot_targets_720() -> None:
    targets = slot_targets(720)
    total = sum(t[2] for t in targets)
    assert total >= 700


def test_fill_slots_dedupes() -> None:
    pool = [
        _card("A", 1, "Creature"),
        _card("A", 1, "Creature"),
        _card("B", 2, "Creature"),
        _card("C", 2, "Creature"),
    ]
    result = fill_slots(pool, 3)
    names = [c.name for c in result]
    assert len(names) == len(set(names))


def test_fill_slots_respects_size() -> None:
    pool = [_card(f"C{i}", i % 4, "Creature") for i in range(100)]
    result = fill_slots(pool, 50)
    assert len(result) <= 50


def test_fill_slots_deterministic_with_seed() -> None:
    pool = [_card(f"C{i}", i % 4, "Creature") for i in range(80)]
    import random
    rng1 = random.Random(42)
    rng2 = random.Random(42)
    r1 = fill_slots(pool, 40, rng=rng1)
    r2 = fill_slots(pool, 40, rng=rng2)
    assert [c.name for c in r1] == [c.name for c in r2]


def test_get_design_pool_no_constraints_uses_game_paper() -> None:
    params = DesignParams(size=360)
    assert params.to_scryfall_query() == ""
    client = MagicMock(spec=ScryfallClient)
    client.search_cards.return_value = []
    pool = get_design_pool(params, client)
    client.search_cards.assert_called_once()
    assert "game:paper" in client.search_cards.call_args[0][0]


def test_get_design_pool_pauper_uses_query() -> None:
    params = build_design_params(rarity="pauper", size=360)
    client = MagicMock(spec=ScryfallClient)
    client.search_cards.return_value = [
        _card("Common1", 1, "Creature"),
        _card("Common2", 2, "Instant"),
    ]
    pool = get_design_pool(params, client)
    assert len(pool) == 2
    client.search_cards.assert_called_once()
    call_args = client.search_cards.call_args[0]
    assert "r:common" in call_args[0]


def test_design_cube_returns_cube_list() -> None:
    params = build_design_params(size=40, rarity="pauper")
    client = MagicMock(spec=ScryfallClient)
    pool = [_card(f"Card{i}", i % 5, "Creature" if i % 2 == 0 else "Instant") for i in range(100)]
    client.search_cards.return_value = pool
    result = design_cube(params, client, seed=123)
    assert isinstance(result, CubeList)
    assert len(result.cards) <= 40
    assert len(result.not_found) == 0
    assert len(result.cards) == len(set(c.name for c in result.cards))
