"""
Orchestrate analysis + LLM to produce human-readable suggestions (cuts, adds, swaps).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from .llm import LLMAdapter, get_default_llm
from .prompts import build_analysis_user_prompt, build_system_prompt

if TYPE_CHECKING:
    from src.cube.analyzer import CubeReport
    from src.data.models import CubeList


@dataclass
class SuggestionResult:
    """Result of LLM-backed suggestions: prose and optional error."""

    text: str
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.error is None


def get_suggestions(
    report: CubeReport,
    cube_list: CubeList,
    llm: Optional[LLMAdapter] = None,
    config_dir: Optional[Path] = None,
    max_tokens: int = 2000,
) -> SuggestionResult:
    """
    Build prompts from the report and card list, call the LLM, return the model's response as prose.

    If llm is None, uses get_default_llm() (e.g. OpenAI when OPENAI_API_KEY is set).
    If no LLM is available, returns a SuggestionResult with error set and empty text.
    """
    if llm is None:
        llm = get_default_llm()
    if llm is None:
        return SuggestionResult(
            text="",
            error="No LLM configured. Set OPENAI_API_KEY in the environment to enable suggestions.",
        )

    system = build_system_prompt(config_dir)
    user = build_analysis_user_prompt(report.to_dict(), cube_list.card_names())

    try:
        text = llm.complete(
            user_content=user,
            system_content=system,
            max_tokens=max_tokens,
        )
        return SuggestionResult(text=text or "(No response from model.)")
    except Exception as e:
        return SuggestionResult(text="", error=str(e))
