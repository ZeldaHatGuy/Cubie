"""Tests for Scryfall client (unit tests with mocked HTTP)."""

import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from src.data.models import Card
from src.data.scryfall import ScryfallClient, _normalize_name_for_cache


def test_normalize_name_for_cache() -> None:
    assert _normalize_name_for_cache("  Lightning   Bolt  ") == "lightning bolt"
    assert _normalize_name_for_cache("Smuggler's Copter") == "smuggler's copter"


def test_scryfall_client_get_card_by_name_empty() -> None:
    client = ScryfallClient()
    assert client.get_card_by_name("") is None
    assert client.get_card_by_name("   ") is None


def test_scryfall_client_get_card_by_name_cached(tmp_path: Path) -> None:
    """When card is in cache, get_card_by_name returns it without an API call."""
    client = ScryfallClient(cache_dir=tmp_path)
    card_data = {
        "object": "card",
        "id": "test-id",
        "name": "Lightning Bolt",
        "cmc": 1,
        "type_line": "Instant",
        "colors": ["R"],
        "color_identity": ["R"],
        "rarity": "common",
        "set": "lea",
    }
    client._set_cached("lightning bolt", card_data)
    card = client.get_card_by_name("Lightning Bolt")
    assert card is not None
    assert card.name == "Lightning Bolt"
    assert card.cmc == 1


def test_scryfall_client_get_card_by_name_api_call() -> None:
    """When not cached, client calls API; we mock the response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "object": "card",
        "id": "api-id",
        "name": "Lightning Bolt",
        "cmc": 1,
        "type_line": "Instant",
        "colors": ["R"],
        "color_identity": ["R"],
        "rarity": "common",
        "set": "lea",
        "set_name": "Limited Edition Alpha",
        "collector_number": "195",
        "mana_cost": "{R}",
    }
    with patch("httpx.Client") as mock_client_class:
        mock_client = MagicMock()
        mock_client.__enter__.return_value.get.return_value = mock_response
        mock_client_class.return_value = mock_client
        client = ScryfallClient()
        card = client.get_card_by_name("Lightning Bolt")
    assert card is not None
    assert card.name == "Lightning Bolt"


def test_scryfall_client_get_card_by_name_404() -> None:
    mock_response = MagicMock()
    mock_response.status_code = 404
    with patch("httpx.Client") as mock_client_class:
        mock_client = MagicMock()
        mock_client.__enter__.return_value.get.return_value = mock_response
        mock_client_class.return_value = mock_client
        client = ScryfallClient()
        card = client.get_card_by_name("Not a Real Card Name XyZ123")
    assert card is None


def test_scryfall_get_cards_collection_empty() -> None:
    client = ScryfallClient()
    cards, nf = client.get_cards_collection([])
    assert cards == []
    assert nf == []


def test_scryfall_resolve_names_empty() -> None:
    client = ScryfallClient()
    cards, not_found = client.resolve_names([])
    assert cards == []
    assert not_found == []
