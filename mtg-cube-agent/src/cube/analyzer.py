"""
Cube analysis (no AI): curve, color balance, CMC distribution, basic counts.

Produces a CubeReport suitable for display and for later LLM/suggestions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.data.models import Card, CubeList

# CMC bucket for "7+" in curve
CURVE_MAX_CMC = 7


@dataclass
class CurveReport:
    """Mana curve: count per CMC bucket. Keys 0..CURVE_MAX_CMC; key CURVE_MAX_CMC = '7+'."""

    by_cmc: dict[int, int] = field(default_factory=dict)
    avg_cmc: float = 0.0
    total_nonland: int = 0  # cards with CMC used (exclude lands for avg if desired; we include all)

    def get_count(self, cmc: int) -> int:
        if cmc <= CURVE_MAX_CMC:
            return self.by_cmc.get(cmc, 0)
        return self.by_cmc.get(CURVE_MAX_CMC, 0)


@dataclass
class ColorReport:
    """Color balance: count of cards per color identity and multicolor/colorless."""

    w: int = 0
    u: int = 0
    b: int = 0
    r: int = 0
    g: int = 0
    multicolor: int = 0  # 2+ colors
    colorless: int = 0
    total: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "W": self.w,
            "U": self.u,
            "B": self.b,
            "R": self.r,
            "G": self.g,
            "multicolor": self.multicolor,
            "colorless": self.colorless,
            "total": self.total,
        }


@dataclass
class TypeReport:
    """Basic type breakdown: creatures, lands, other (noncreature nonland)."""

    creatures: int = 0
    lands: int = 0
    other: int = 0
    total: int = 0


@dataclass
class CubeReport:
    """Full analysis report: size, curve, color pie, types, archetype support, possible cuts."""

    total_cards: int = 0
    not_found_count: int = 0
    curve: CurveReport = field(default_factory=CurveReport)
    colors: ColorReport = field(default_factory=ColorReport)
    types: TypeReport = field(default_factory=TypeReport)
    # Phase 4: archetypes & metrics
    archetype_support: dict[str, int] = field(default_factory=dict)
    card_archetype_tags: dict[str, list[str]] = field(default_factory=dict)
    redundancy_groups: list[dict] = field(default_factory=list)
    power_outliers: list[dict] = field(default_factory=list)
    possible_cuts: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serializable for API / LLM."""
        return {
            "total_cards": self.total_cards,
            "not_found_count": self.not_found_count,
            "curve": {
                "by_cmc": self.curve.by_cmc,
                "avg_cmc": round(self.curve.avg_cmc, 2),
                "total_nonland": self.curve.total_nonland,
            },
            "colors": self.colors.to_dict(),
            "types": {
                "creatures": self.types.creatures,
                "lands": self.types.lands,
                "other": self.types.other,
                "total": self.types.total,
            },
            "archetype_support": self.archetype_support,
            "card_archetype_tags": self.card_archetype_tags,
            "redundancy_groups": self.redundancy_groups,
            "power_outliers": self.power_outliers,
            "possible_cuts": self.possible_cuts,
        }


def analyze_curve(cards: list["Card"]) -> CurveReport:
    """Build CMC distribution. CMC 7+ is bucketed as CURVE_MAX_CMC."""
    by_cmc: dict[int, int] = {}
    total_cmc = 0.0
    count = 0
    for c in cards:
        cmc = int(c.cmc) if c.cmc is not None else 0
        if cmc > CURVE_MAX_CMC:
            cmc = CURVE_MAX_CMC
        by_cmc[cmc] = by_cmc.get(cmc, 0) + 1
        total_cmc += c.cmc or 0
        count += 1
    avg = total_cmc / count if count else 0.0
    return CurveReport(by_cmc=by_cmc, avg_cmc=avg, total_nonland=count)


def analyze_colors(cards: list["Card"]) -> ColorReport:
    """Count cards by color identity (W, U, B, R, G, multicolor, colorless)."""
    r = ColorReport()
    for c in cards:
        id_ = (c.color_identity or c.colors or [])[:]
        id_ = [x.upper() for x in id_ if isinstance(x, str)]
        r.total += 1
        if not id_:
            r.colorless += 1
        elif len(id_) >= 2:
            r.multicolor += 1
        else:
            for col in id_:
                if col == "W":
                    r.w += 1
                elif col == "U":
                    r.u += 1
                elif col == "B":
                    r.b += 1
                elif col == "R":
                    r.r += 1
                elif col == "G":
                    r.g += 1
    return r


def analyze_types(cards: list["Card"]) -> TypeReport:
    """Break down by Creature, Land, Other."""
    t = TypeReport()
    for c in cards:
        line = (c.type_line or "").lower()
        t.total += 1
        if "creature" in line:
            t.creatures += 1
        elif "land" in line:
            t.lands += 1
        else:
            t.other += 1
    return t


def analyze_cube(cards: list["Card"]) -> CubeReport:
    """Build full report from a list of Card, including archetype support and possible cuts."""
    from .metrics import (
        compute_archetype_support,
        find_redundancy,
        find_power_outliers,
        suggest_possible_cuts,
    )

    curve = analyze_curve(cards)
    colors = analyze_colors(cards)
    types = analyze_types(cards)
    archetype_support, card_tags = compute_archetype_support(cards)
    redundancy_groups = find_redundancy(cards)
    power_outliers = find_power_outliers(cards)
    possible_cuts = suggest_possible_cuts(cards, card_tags, redundancy_groups, power_outliers)

    return CubeReport(
        total_cards=len(cards),
        not_found_count=0,
        curve=curve,
        colors=colors,
        types=types,
        archetype_support=archetype_support,
        card_archetype_tags=card_tags,
        redundancy_groups=redundancy_groups,
        power_outliers=power_outliers,
        possible_cuts=possible_cuts,
    )


def analyze(cube_list: CubeList) -> CubeReport:
    """
    Analyze a CubeList (resolved cards + not_found). Report uses only resolved cards;
    not_found_count is set so the client can show "X cards could not be resolved".
    """
    report = analyze_cube(cube_list.cards)
    report.not_found_count = len(cube_list.not_found)
    return report
