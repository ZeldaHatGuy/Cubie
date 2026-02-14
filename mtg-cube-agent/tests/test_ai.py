"""Tests for AI module: prompts and suggestions with mocked LLM."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from src.data.models import Card, CubeList
from src.cube.analyzer import analyze_cube, CubeReport
from src.ai.prompts import (
    load_cube_knowledge,
    build_archetype_summary,
    build_system_prompt,
    build_analysis_user_prompt,
)
from src.ai.suggestions import get_suggestions, SuggestionResult
from src.ai.llm import LLMAdapter


def _card(name: str, cmc: float = 0, type_line: str = "") -> Card:
    return Card(name=name, scryfall_id=name, cmc=cmc, type_line=type_line)


def test_load_cube_knowledge() -> None:
    text = load_cube_knowledge()
    assert "cube" in text.lower()
    assert len(text) > 100


def test_build_archetype_summary() -> None:
    summary = build_archetype_summary()
    assert "aggro" in summary.lower() or "reanimator" in summary.lower() or len(summary) > 0


def test_build_system_prompt() -> None:
    prompt = build_system_prompt()
    assert "expert" in prompt.lower() or "cube" in prompt.lower()
    assert "archetype" in prompt.lower() or "Archetypes" in prompt


def test_build_analysis_user_prompt() -> None:
    report = {
        "total_cards": 2,
        "curve": {"by_cmc": {1: 1, 2: 1}},
        "possible_cuts": [{"card": "X", "reason": "redundant"}],
    }
    cards = ["Lightning Bolt", "Counterspell"]
    prompt = build_analysis_user_prompt(report, cards)
    assert "Lightning Bolt" in prompt
    assert "Possible cuts" in prompt or "possible_cuts" in prompt or "Suggested cuts" in prompt
    assert "2 cards" in prompt or "2" in prompt


def test_get_suggestions_no_llm_returns_error() -> None:
    cards = [_card("Bolt", 1), _card("Counterspell", 2)]
    report = analyze_cube(cards)
    cube_list = CubeList(cards=cards, not_found=[])
    with patch("src.ai.suggestions.get_default_llm", return_value=None):
        result = get_suggestions(report, cube_list, llm=None)
    assert isinstance(result, SuggestionResult)
    assert not result.success
    assert result.error is not None
    assert "OPENAI_API_KEY" in result.error or "No LLM" in result.error


def test_get_suggestions_with_mock_llm() -> None:
    mock = MagicMock(spec=LLMAdapter)
    mock.complete.return_value = "## Summary\nTest cube.\n\n## Suggested cuts\n- Bolt (redundant)."
    cards = [_card("Bolt", 1), _card("Counterspell", 2)]
    report = analyze_cube(cards)
    cube_list = CubeList(cards=cards, not_found=[])
    result = get_suggestions(report, cube_list, llm=mock)
    assert result.success
    assert "Summary" in result.text
    mock.complete.assert_called_once()
    call_kw = mock.complete.call_args[1]
    assert "user_content" in call_kw
    assert "system_content" in call_kw
    assert "Bolt" in call_kw["user_content"] or "Counterspell" in call_kw["user_content"]
