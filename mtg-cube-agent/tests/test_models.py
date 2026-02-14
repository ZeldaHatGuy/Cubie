"""Tests for Card and CubeList models."""

from src.data.models import Card, CubeList


def test_card_from_scryfall_minimal() -> None:
    data = {
        "id": "abc-123",
        "name": "Lightning Bolt",
        "cmc": 1,
        "type_line": "Instant",
        "colors": ["R"],
        "color_identity": ["R"],
        "mana_cost": "{R}",
        "rarity": "common",
        "set": "lea",
        "set_name": "Limited Edition Alpha",
        "collector_number": "195",
    }
    card = Card.from_scryfall(data)
    assert card.name == "Lightning Bolt"
    assert card.scryfall_id == "abc-123"
    assert card.cmc == 1
    assert card.colors == ["R"]
    assert card.type_line == "Instant"
    assert card.rarity == "common"
    assert card.set == "lea"
    assert not card.is_creature()


def test_card_from_scryfall_with_image() -> None:
    data = {
        "id": "x",
        "name": "Birds of Paradise",
        "image_uris": {"normal": "https://example.com/normal.png", "small": "https://example.com/small.png"},
    }
    card = Card.from_scryfall(data)
    assert card.image_url == "https://example.com/normal.png"


def test_card_from_scryfall_dfc_uses_first_face_image() -> None:
    data = {
        "id": "x",
        "name": "Delver // Insect",
        "card_faces": [
            {"name": "Delver", "image_uris": {"normal": "https://example.com/front.png"}},
            {"name": "Insect", "image_uris": {"normal": "https://example.com/back.png"}},
        ],
    }
    card = Card.from_scryfall(data)
    assert card.image_url == "https://example.com/front.png"


def test_card_is_creature() -> None:
    card = Card(name="Goyf", type_line="Creature — Lhurgoyf", scryfall_id="x")
    assert card.is_creature()
    card2 = Card(name="Bolt", type_line="Instant", scryfall_id="y")
    assert not card2.is_creature()


def test_cube_list_total_requested() -> None:
    c = Card(name="X", scryfall_id="1")
    cl = CubeList(cards=[c, c], not_found=["Missing Card"])
    assert cl.total_requested == 3
    assert cl.card_names() == ["X", "X"]
