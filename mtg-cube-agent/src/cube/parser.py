"""
Parse cube lists from raw text (one card per line) or CSV.

Produces a list of card name strings; use resolve_cube_list() with a
ScryfallClient to get a CubeList of Card objects.
"""

import csv
import io
import re
from pathlib import Path
from typing import Optional, Union

from src.data.models import Card, CubeList
from src.data.scryfall import ScryfallClient


def parse_raw_text(text: str) -> list[str]:
    """
    Parse a pasted list: one card per line.
    - Strips leading/trailing whitespace and empty lines.
    - Removes leading numbers/dots (e.g. "1. Lightning Bolt" -> "Lightning Bolt").
    - Skips lines that start with # (comment).
    - Deduplicates while preserving order.
    """
    names: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Strip leading "1. " or "1 " or "- " etc.
        line = re.sub(r"^\s*\d+[.)]\s*", "", line)
        line = re.sub(r"^\s*[-*]\s*", "", line).strip()
        if not line:
            continue
        # CSV might have extra columns; take first column only if we see a comma
        if "," in line:
            line = line.split(",")[0].strip()
        key = line.lower()
        if key not in seen:
            seen.add(key)
            names.append(line)
    return names


def parse_csv(text_or_path: Union[str, Path]) -> list[str]:
    """
    Parse CSV content. Tries to detect a 'name' or 'Card Name' column;
    otherwise uses the first column. Returns list of card name strings.
    """
    if isinstance(text_or_path, Path):
        content = text_or_path.read_text(encoding="utf-8", errors="replace")
    else:
        content = text_or_path

    reader = csv.reader(io.StringIO(content))
    rows = list(reader)
    if not rows:
        return []

    header = [c.strip().lower() for c in rows[0]]
    name_col = 0
    for i, h in enumerate(header):
        if h in ("name", "card name", "card", "cardname"):
            name_col = i
            break

    names: list[str] = []
    seen: set[str] = set()
    for row in rows[1:]:
        if not row or name_col >= len(row):
            continue
        name = row[name_col].strip()
        if not name:
            continue
        key = name.lower()
        if key not in seen:
            seen.add(key)
            names.append(name)
    return names


def detect_format(text: str) -> str:
    """Return 'csv' if content looks like CSV (header with comma), else 'text'."""
    first_line = text.strip().split("\n")[0] if text else ""
    if "," in first_line and not first_line.strip().startswith("#"):
        return "csv"
    return "text"


def parse_list(text: str, format: str = "auto") -> list[str]:
    """
    Parse a cube list string into card names.
    format: 'auto' (detect), 'text', or 'csv'.
    """
    if format == "auto":
        format = detect_format(text)
    if format == "csv":
        return parse_csv(text)
    return parse_raw_text(text)


def resolve_cube_list(
    names: list[str],
    client: ScryfallClient,
    use_fuzzy: bool = False,
) -> CubeList:
    """
    Resolve a list of card names to a CubeList (cards + not_found) using the Scryfall client.
    """
    cards, not_found = client.resolve_names(names, use_fuzzy=use_fuzzy)
    return CubeList(cards=cards, not_found=not_found)


def load_and_resolve(
    text: str,
    client: Optional[ScryfallClient] = None,
    format: str = "auto",
    use_fuzzy: bool = False,
) -> CubeList:
    """
    Parse text (paste or CSV) and resolve to a CubeList.
    If client is None, creates a default ScryfallClient (no cache).
    """
    names = parse_list(text, format=format)
    if client is None:
        client = ScryfallClient()
    return resolve_cube_list(names, client, use_fuzzy=use_fuzzy)
