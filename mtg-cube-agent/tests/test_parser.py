"""Tests for cube list parser."""

import pytest
from src.cube.parser import (
    parse_raw_text,
    parse_csv,
    parse_list,
    detect_format,
    resolve_cube_list,
)
from src.data.models import CubeList
from src.data.scryfall import ScryfallClient


def test_parse_raw_text_one_per_line() -> None:
    text = """
    Lightning Bolt
    Birds of Paradise
    Counterspell
    """
    assert parse_raw_text(text) == ["Lightning Bolt", "Birds of Paradise", "Counterspell"]


def test_parse_raw_text_strips_numbers() -> None:
    text = "1. Lightning Bolt\n2. Counterspell\n3. Serra Angel"
    assert parse_raw_text(text) == ["Lightning Bolt", "Counterspell", "Serra Angel"]


def test_parse_raw_text_skips_comments() -> None:
    text = "# Main cube\nLightning Bolt\n# Sideboard\nCounterspell"
    assert parse_raw_text(text) == ["Lightning Bolt", "Counterspell"]


def test_parse_raw_text_deduplicates() -> None:
    text = "Bolt\nLightning Bolt\nBolt"
    result = parse_raw_text(text)
    assert result == ["Bolt", "Lightning Bolt"]  # first occurrence wins, dedupe by lower


def test_parse_raw_text_takes_first_column_if_comma() -> None:
    text = "Lightning Bolt, 1\nCounterspell, 2"
    assert parse_raw_text(text) == ["Lightning Bolt", "Counterspell"]


def test_parse_csv_name_column() -> None:
    text = "name,count,set\nLightning Bolt,1,lea\nCounterspell,1,2ed"
    assert parse_csv(text) == ["Lightning Bolt", "Counterspell"]


def test_parse_csv_first_column_if_no_name_header() -> None:
    text = "Card,Qty\nLightning Bolt,1\nCounterspell,1"
    # header has "card" -> matches "card" for name column
    assert parse_csv(text) == ["Lightning Bolt", "Counterspell"]


def test_parse_csv_empty() -> None:
    assert parse_csv("") == []
    assert parse_csv("name\n") == []


def test_detect_format() -> None:
    assert detect_format("Lightning Bolt\nCounterspell") == "text"
    assert detect_format("name,set\nLightning Bolt,lea") == "csv"
    assert detect_format("# comment\nLightning Bolt") == "text"


def test_parse_list_auto_text() -> None:
    text = "Lightning Bolt\nCounterspell"
    assert parse_list(text, "auto") == ["Lightning Bolt", "Counterspell"]


def test_parse_list_auto_csv() -> None:
    text = "name,set\nLightning Bolt,lea"
    assert parse_list(text, "auto") == ["Lightning Bolt"]


def test_resolve_cube_list_structure() -> None:
    """resolve_cube_list returns CubeList with cards + not_found from client.resolve_names."""
    from unittest.mock import MagicMock
    names = ["Lightning Bolt", "Counterspell", "Not Found Card"]
    card1 = Card(name="Lightning Bolt", scryfall_id="1")
    card2 = Card(name="Counterspell", scryfall_id="2")
    client = MagicMock(spec=ScryfallClient)
    client.resolve_names.return_value = ([card1, card2], ["Not Found Card"])
    result = resolve_cube_list(names, client)
    assert isinstance(result, CubeList)
    assert len(result.cards) == 2
    assert result.not_found == ["Not Found Card"]
    assert result.card_names() == ["Lightning Bolt", "Counterspell"]
