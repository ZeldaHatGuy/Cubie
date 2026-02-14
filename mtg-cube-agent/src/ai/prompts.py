"""
Prompts for cube analysis suggestions: system (cube knowledge) + user (report + ask for cuts/adds/swaps).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.cube.params import load_archetypes


def load_cube_knowledge(config_dir: Path | None = None) -> str:
    """Load config/cube_knowledge.md for system context, or return a short default."""
    if config_dir is None:
        config_dir = Path(__file__).resolve().parent.parent.parent
    path = config_dir / "config" / "cube_knowledge.md"
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return (
        "A cube is a curated set of Magic: The Gathering cards (typically 360–720+) that players draft from. "
        "Design principles: mana curve, color balance, and supporting multiple archetypes (e.g. aggro, control, reanimator)."
    )


def build_archetype_summary(config_dir: Path | None = None) -> str:
    """Short summary of archetype names and descriptions for the prompt."""
    archetypes = load_archetypes(config_dir)
    lines = []
    for a in archetypes:
        if not isinstance(a, dict) or "id" not in a:
            continue
        aid = a.get("id", "")
        name = a.get("name", aid)
        desc = (a.get("description") or "").strip()
        if desc:
            lines.append(f"- **{name}** ({aid}): {desc}")
        else:
            lines.append(f"- **{name}** ({aid})")
    return "\n".join(lines) if lines else "No archetypes loaded."


def build_system_prompt(config_dir: Path | None = None) -> str:
    """System prompt: cube basics + archetype summary. Used for analysis suggestions."""
    knowledge = load_cube_knowledge(config_dir)
    archetypes = build_archetype_summary(config_dir)
    return f"""You are an expert Magic: The Gathering cube designer. You help users analyze cube lists and suggest concrete edits (cuts, adds, swaps) with clear reasoning.

## Cube design context

{knowledge}

## Archetypes Cubie recognizes

{archetypes}

When suggesting cuts, consider: redundancy, power-level outliers, weak archetype support, and curve/color balance. When suggesting adds, suggest specific card names that fill gaps (curve, color, or archetype). Keep suggestions concise and actionable. Use markdown for readability (headers, bullet lists)."""


def build_analysis_user_prompt(
    report_dict: dict[str, Any],
    card_names: list[str],
    max_cards_in_prompt: int = 200,
) -> str:
    """
    User prompt: summary of the report + card list (truncated if huge) + ask for suggestions.
    """
    card_list = card_names[:max_cards_in_prompt]
    if len(card_names) > max_cards_in_prompt:
        card_list_str = "\n".join(card_list) + f"\n... and {len(card_names) - max_cards_in_prompt} more cards."
    else:
        card_list_str = "\n".join(card_list)

    report_json = json.dumps(report_dict, indent=2)

    return f"""Below is an analysis of a cube list and the list of card names. Provide suggestions in the following format.

## Cube analysis (JSON)

{report_json}

## Card list ({len(card_names)} cards)

{card_list_str}

---

Please respond with:

1. **Summary** – 2–3 sentences on the cube's strengths and main issues (curve, color balance, archetype support).
2. **Suggested cuts** – Up to 10 cards to consider cutting, with one sentence of reasoning each. Prefer the "possible_cuts" and "power_outliers" from the analysis when relevant.
3. **Suggested adds** – Up to 10 cards to consider adding to fix gaps (curve, color, or archetype). Name specific cards.
4. **Optional swaps** – Up to 5 pairs (card to cut → card to add) with brief reasoning.

Be specific and actionable. Use card names exactly as in the list when referring to cuts."""
