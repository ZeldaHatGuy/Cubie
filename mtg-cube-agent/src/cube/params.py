"""
Parameter normalizer for cube design.

Maps user-facing parameters (Pauper, Peasant, time period, etc.) into
Scryfall query fragments and internal constraint objects.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

import yaml


class RarityConstraint(str, Enum):
    """Rarity restriction for the card pool."""

    ANY = "any"
    PAUPER = "pauper"  # commons only
    PEASANT = "peasant"  # commons + uncommons


# Scryfall format names for legal: / f: (see scryfall.com/docs/syntax)
SUPPORTED_FORMATS = frozenset({
    "standard", "pioneer", "modern", "legacy", "vintage",
    "commander", "pauper", "historic", "timeless", "gladiator",
    "premodern", "predh", "oldschool",
})


@dataclass
class TimePeriodConstraint:
    """Restrict cards by release date and/or format legality."""

    release_year_min: Optional[int] = None  # e.g. 2010
    release_year_max: Optional[int] = None  # e.g. 2020
    format_legal: Optional[str] = None  # e.g. "modern", "pioneer"

    def __post_init__(self) -> None:
        if self.format_legal is not None and self.format_legal.lower() not in SUPPORTED_FORMATS:
            raise ValueError(
                f"format_legal must be one of {sorted(SUPPORTED_FORMATS)}, got {self.format_legal!r}"
            )
        if self.format_legal:
            self.format_legal = self.format_legal.lower()


@dataclass
class DesignParams:
    """Normalized design parameters (used by design logic and API)."""

    size: int = 360
    rarity: RarityConstraint = RarityConstraint.ANY
    time_period: Optional[TimePeriodConstraint] = None
    # Optional: power_level, theme, archetypes, etc. can be added here
    power_level: Optional[str] = None
    theme: Optional[str] = None
    archetype_ids: list[str] = field(default_factory=list)

    def to_scryfall_fragments(self) -> list[str]:
        """
        Return a list of Scryfall query fragments that must all be satisfied
        (AND). For Peasant we need (r:common or r:uncommon), which is a single
        fragment with OR inside.
        """
        parts: list[str] = []

        # Rarity
        if self.rarity == RarityConstraint.PAUPER:
            parts.append("r:common")
        elif self.rarity == RarityConstraint.PEASANT:
            # Scryfall: "or" between terms for OR
            parts.append("(r:common or r:uncommon)")

        # Time period
        if self.time_period:
            tp = self.time_period
            if tp.release_year_min is not None:
                parts.append(f"year>={tp.release_year_min}")
            if tp.release_year_max is not None:
                parts.append(f"year<={tp.release_year_max}")
            if tp.format_legal:
                parts.append(f"f:{tp.format_legal}")

        return parts

    def to_scryfall_query(self) -> str:
        """
        Combine all constraints into a single Scryfall search query (q=).
        Terms are ANDed. For Peasant we emit one fragment with OR inside.
        """
        fragments = self.to_scryfall_fragments()
        return " ".join(fragments) if fragments else ""

    def requires_multiple_queries(self) -> bool:
        """
        Peasant could be implemented as two queries (r:common, r:uncommon)
        merged client-side if a single "or" query is awkward. Currently we
        use one query with (r:common or r:uncommon).
        """
        return False


def normalize_rarity(value: Optional[str]) -> RarityConstraint:
    """Normalize user input to RarityConstraint."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return RarityConstraint.ANY
    v = str(value).strip().lower()
    if v in ("pauper", "commons", "common"):
        return RarityConstraint.PAUPER
    if v in ("peasant", "commons and uncommons", "uncommons"):
        return RarityConstraint.PEASANT
    if v in ("any", "all", "unrestricted", ""):
        return RarityConstraint.ANY
    return RarityConstraint.ANY


def normalize_time_period(
    *,
    release_year_min: Optional[int] = None,
    release_year_max: Optional[int] = None,
    format_legal: Optional[str] = None,
) -> Optional[TimePeriodConstraint]:
    """Build TimePeriodConstraint from user inputs. Returns None if nothing set."""
    if release_year_min is None and release_year_max is None and not format_legal:
        return None
    return TimePeriodConstraint(
        release_year_min=release_year_min,
        release_year_max=release_year_max,
        format_legal=format_legal or None,
    )


def build_design_params(
    size: int = 360,
    rarity: Optional[str] = None,
    release_year_min: Optional[int] = None,
    release_year_max: Optional[int] = None,
    format_legal: Optional[str] = None,
    power_level: Optional[str] = None,
    theme: Optional[str] = None,
    archetype_ids: Optional[list[str]] = None,
) -> DesignParams:
    """Build DesignParams from raw user/form inputs."""
    time_period = normalize_time_period(
        release_year_min=release_year_min,
        release_year_max=release_year_max,
        format_legal=format_legal,
    )
    return DesignParams(
        size=max(1, min(2000, size)),  # clamp size
        rarity=normalize_rarity(rarity),
        time_period=time_period,
        power_level=power_level,
        theme=theme,
        archetype_ids=archetype_ids or [],
    )


def load_archetypes(config_dir: Optional[Path] = None) -> list[dict]:
    """Load archetype definitions from config/archetypes.yaml."""
    if config_dir is None:
        # Default: project root is parent of src/
        config_dir = Path(__file__).resolve().parent.parent.parent
    config_path = config_dir / "config" / "archetypes.yaml"
    if not config_path.exists():
        return []
    with open(config_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("archetypes") or []


def get_archetype_ids(config_dir: Optional[Path] = None) -> list[str]:
    """Return list of archetype ids for validation and UI options."""
    archetypes = load_archetypes(config_dir)
    return [a["id"] for a in archetypes if isinstance(a, dict) and "id" in a]


def load_design_params_from_file(path: Path) -> dict:
    """
    Load design parameters from a YAML file for CLI/config use.
    Returns a dict with keys: size, rarity, release_year_min, release_year_max, format_legal, seed, etc.
    CLI flags should override these. Expected format:
      size: 360
      rarity: pauper
      release_year_min: 2010
      release_year_max: 2020
      format_legal: modern
      seed: 42
    """
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return {
        "size": data.get("size"),
        "rarity": data.get("rarity"),
        "release_year_min": data.get("release_year_min"),
        "release_year_max": data.get("release_year_max"),
        "format_legal": data.get("format_legal"),
        "seed": data.get("seed"),
        "power_level": data.get("power_level"),
        "theme": data.get("theme"),
        "archetype_ids": data.get("archetype_ids"),
    }
