"""
Data models for cards and cube lists.

Card is a simplified view of Scryfall's card object for analysis and export.
CubeList holds resolved cards and any names that could not be found.
"""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Card:
    """
    A single card with fields needed for cube analysis and Cube Cobra export.
    Built from a Scryfall API card object.
    """

    name: str
    scryfall_id: str
    oracle_id: Optional[str] = None
    cmc: float = 0.0
    type_line: str = ""
    colors: list[str] = field(default_factory=list)
    color_identity: list[str] = field(default_factory=list)
    mana_cost: str = ""
    rarity: str = ""
    set: str = ""
    set_name: str = ""
    collector_number: str = ""
    oracle_text: Optional[str] = None
    power: Optional[str] = None
    toughness: Optional[str] = None
    image_uris: Optional[dict[str, str]] = None
    # Front image URL for Cube Cobra / UI (normal or small)
    image_url: Optional[str] = None
    released_at: Optional[str] = None

    @classmethod
    def from_scryfall(cls, data: dict[str, Any]) -> "Card":
        """Build a Card from a Scryfall API card object."""
        # Image: top-level image_uris, or first face for DFCs
        image_uris = data.get("image_uris")
        if not image_uris and data.get("card_faces"):
            image_uris = data["card_faces"][0].get("image_uris")
        image_url = None
        if image_uris:
            image_url = image_uris.get("normal") or image_uris.get("small") or image_uris.get("large")

        colors = data.get("colors") or []
        color_identity = data.get("color_identity") or []

        return cls(
            name=data.get("name", ""),
            scryfall_id=data.get("id", ""),
            oracle_id=data.get("oracle_id"),
            cmc=float(data.get("cmc", 0) or 0),
            type_line=data.get("type_line", ""),
            colors=colors if isinstance(colors, list) else list(colors),
            color_identity=color_identity if isinstance(color_identity, list) else list(color_identity),
            mana_cost=data.get("mana_cost", ""),
            rarity=data.get("rarity", ""),
            set=data.get("set", ""),
            set_name=data.get("set_name", ""),
            collector_number=str(data.get("collector_number", "")),
            oracle_text=data.get("oracle_text"),
            power=data.get("power"),
            toughness=data.get("toughness"),
            image_uris=image_uris,
            image_url=image_url,
            released_at=data.get("released_at"),
        )

    def is_creature(self) -> bool:
        return "Creature" in self.type_line


@dataclass
class CubeList:
    """A cube list: resolved cards and any names that failed to resolve."""

    cards: list[Card] = field(default_factory=list)
    not_found: list[str] = field(default_factory=list)

    @property
    def total_requested(self) -> int:
        return len(self.cards) + len(self.not_found)

    def card_names(self) -> list[str]:
        return [c.name for c in self.cards]
