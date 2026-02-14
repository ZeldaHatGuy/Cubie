"""Pydantic request/response models for the API."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    list_text: str = Field(..., description="Pasted cube list (one card per line or CSV)")
    format: str = Field("auto", description="auto | text | csv")
    include_suggestions: bool = Field(True, description="Whether to call LLM for cuts/adds/swaps")


class DesignRequest(BaseModel):
    size: int = Field(360, ge=1, le=2000)
    rarity: Optional[str] = Field("any", description="any | pauper | peasant")
    release_year_min: Optional[int] = None
    release_year_max: Optional[int] = None
    format_legal: Optional[str] = Field(None, description="e.g. modern, pioneer")
    seed: Optional[int] = None


class CardOut(BaseModel):
    name: str
    scryfall_id: str = ""
    cmc: float = 0
    type_line: str = ""
    color_identity: list[str] = []
    set: str = ""
    collector_number: str = ""
    rarity: str = ""
    image_url: Optional[str] = None

    class Config:
        from_attributes = True


class AnalyzeResponse(BaseModel):
    report: dict[str, Any]
    suggestions: Optional[dict[str, Any]] = None
    cards: list[CardOut] = []
    not_found: list[str] = []


class DesignResponse(BaseModel):
    cards: list[CardOut] = []
    not_found: list[str] = []


class ExportCsvRequest(BaseModel):
    cards: list[dict[str, Any]] = Field(..., description="List of card objects with at least 'name'")


def card_to_out(card: Any) -> CardOut:
    """Build CardOut from a Card or dict."""
    if hasattr(card, "name"):
        return CardOut(
            name=card.name,
            scryfall_id=getattr(card, "scryfall_id", "") or "",
            cmc=getattr(card, "cmc", 0) or 0,
            type_line=getattr(card, "type_line", "") or "",
            color_identity=getattr(card, "color_identity", []) or [],
            set=getattr(card, "set", "") or "",
            collector_number=getattr(card, "collector_number", "") or "",
            rarity=getattr(card, "rarity", "") or "",
            image_url=getattr(card, "image_url", None),
        )
    d = card if isinstance(card, dict) else {}
    return CardOut(
        name=d.get("name", ""),
        scryfall_id=d.get("scryfall_id", ""),
        cmc=d.get("cmc", 0),
        type_line=d.get("type_line", ""),
        color_identity=d.get("color_identity", []) or [],
        set=d.get("set", ""),
        collector_number=d.get("collector_number", ""),
        rarity=d.get("rarity", ""),
        image_url=d.get("image_url"),
    )
