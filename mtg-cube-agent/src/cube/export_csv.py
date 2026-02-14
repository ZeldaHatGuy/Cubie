"""
Export a list of Card objects as Cube Cobra–compatible CSV.

Columns: name (required), CMC, Type, Color, Set, Collector Number, Rarity, image URL.
"""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    from src.data.models import Card

CUBE_COBRA_HEADERS = [
    "name",
    "CMC",
    "Type",
    "Color",
    "Set",
    "Collector Number",
    "Rarity",
    "image URL",
]


def _color_string(colors: list[str]) -> str:
    """WUBRG order, e.g. 'WU' or '' for colorless."""
    order = ["W", "U", "B", "R", "G"]
    return "".join(c for c in order if c in [x.upper() for x in colors])


def _card_row(c: "Card | dict") -> list:
    """One row for CSV from Card or dict."""
    if isinstance(c, dict):
        name = c.get("name", "")
        identity = c.get("color_identity") or c.get("colors") or []
        cmc = c.get("cmc")
        return [
            name,
            int(cmc) if cmc is not None else "",
            c.get("type_line", "") or "",
            _color_string(identity),
            c.get("set", "") or "",
            c.get("collector_number", "") or "",
            c.get("rarity", "") or "",
            c.get("image_url", "") or "",
        ]
    color = _color_string(c.color_identity or c.colors or [])
    return [
        c.name,
        int(c.cmc) if c.cmc is not None else "",
        c.type_line or "",
        color,
        c.set or "",
        c.collector_number or "",
        c.rarity or "",
        c.image_url or "",
    ]


def export_cube_to_csv(cards: list["Card | dict"]) -> str:
    """
    Return a CSV string suitable for Cube Cobra import.
    cards: list of Card objects or dicts with name, cmc, type_line, color_identity/set/collector_number/rarity/image_url.
    """
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(CUBE_COBRA_HEADERS)
    for c in cards:
        writer.writerow(_card_row(c))
    return out.getvalue()
