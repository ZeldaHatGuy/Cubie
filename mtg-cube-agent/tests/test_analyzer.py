"""Tests for cube analyzer (curve, colors, types, report)."""

from src.data.models import Card, CubeList
from src.cube.analyzer import (
    CurveReport,
    ColorReport,
    TypeReport,
    CubeReport,
    analyze_curve,
    analyze_colors,
    analyze_types,
    analyze_cube,
    analyze,
    CURVE_MAX_CMC,
)


def _card(name: str, cmc: float = 0, color_identity: list[str] | None = None, type_line: str = "") -> Card:
    return Card(
        name=name,
        scryfall_id=name,
        cmc=cmc,
        color_identity=color_identity or [],
        type_line=type_line,
    )


def test_analyze_curve() -> None:
    cards = [
        _card("Bolt", 1),
        _card("Counterspell", 2),
        _card("Serra Angel", 4),
        _card("Bolt2", 1),
    ]
    r = analyze_curve(cards)
    assert r.by_cmc.get(1) == 2
    assert r.by_cmc.get(2) == 1
    assert r.by_cmc.get(4) == 1
    assert r.avg_cmc == (1 + 2 + 4 + 1) / 4
    assert r.total_nonland == 4


def test_analyze_curve_high_cmc_bucketed() -> None:
    cards = [_card("Big", 8), _card("Huge", 10)]
    r = analyze_curve(cards)
    assert r.by_cmc.get(CURVE_MAX_CMC) == 2


def test_analyze_curve_empty() -> None:
    r = analyze_curve([])
    assert r.by_cmc == {}
    assert r.avg_cmc == 0.0


def test_analyze_colors() -> None:
    cards = [
        _card("W", color_identity=["W"]),
        _card("U", color_identity=["U"]),
        _card("WR", color_identity=["W", "R"]),
        _card("Colorless"),
    ]
    r = analyze_colors(cards)
    assert r.w == 1
    assert r.u == 1
    assert r.multicolor == 1
    assert r.colorless == 1
    assert r.total == 4


def test_analyze_colors_uses_color_identity() -> None:
    cards = [_card("Dual", color_identity=["U", "B"])]
    r = analyze_colors(cards)
    assert r.multicolor == 1
    assert r.u == 0 and r.b == 0  # counted in multicolor only


def test_analyze_types() -> None:
    cards = [
        _card("Goyf", type_line="Creature — Lhurgoyf"),
        _card("Forest", type_line="Basic Land — Forest"),
        _card("Bolt", type_line="Instant"),
    ]
    r = analyze_types(cards)
    assert r.creatures == 1
    assert r.lands == 1
    assert r.other == 1
    assert r.total == 3


def test_analyze_cube() -> None:
    cards = [
        _card("A", 1, color_identity=["R"], type_line="Instant"),
        _card("B", 2, color_identity=["U"], type_line="Creature"),
    ]
    report = analyze_cube(cards)
    assert report.total_cards == 2
    assert report.curve.by_cmc.get(1) == 1
    assert report.curve.by_cmc.get(2) == 1
    assert report.colors.r == 1
    assert report.colors.u == 1
    assert report.types.creatures == 1
    assert report.types.other == 1


def test_analyze_cube_list_sets_not_found() -> None:
    cards = [_card("Bolt", 1)]
    cube_list = CubeList(cards=cards, not_found=["Missing One", "Missing Two"])
    report = analyze(cube_list)
    assert report.total_cards == 1
    assert report.not_found_count == 2


def test_cube_report_to_dict() -> None:
    cards = [_card("Bolt", 1, color_identity=["R"], type_line="Instant")]
    report = analyze_cube(cards)
    d = report.to_dict()
    assert d["total_cards"] == 1
    assert "curve" in d
    assert d["curve"]["by_cmc"] == {1: 1}
    assert "colors" in d
    assert d["colors"]["R"] == 1
    assert "types" in d
    assert "archetype_support" in d
    assert "card_archetype_tags" in d
    assert "redundancy_groups" in d
    assert "power_outliers" in d
    assert "possible_cuts" in d
