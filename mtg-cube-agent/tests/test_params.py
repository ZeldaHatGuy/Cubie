"""Tests for cube parameter normalization."""

import pytest
from src.cube.params import (
    RarityConstraint,
    TimePeriodConstraint,
    DesignParams,
    build_design_params,
    normalize_rarity,
    normalize_time_period,
    load_archetypes,
    get_archetype_ids,
)


def test_normalize_rarity() -> None:
    assert normalize_rarity(None) == RarityConstraint.ANY
    assert normalize_rarity("") == RarityConstraint.ANY
    assert normalize_rarity("pauper") == RarityConstraint.PAUPER
    assert normalize_rarity("Pauper") == RarityConstraint.PAUPER
    assert normalize_rarity("peasant") == RarityConstraint.PEASANT
    assert normalize_rarity("any") == RarityConstraint.ANY


def test_normalize_time_period() -> None:
    assert normalize_time_period() is None
    t = normalize_time_period(release_year_min=2010, release_year_max=2020)
    assert t is not None
    assert t.release_year_min == 2010
    assert t.release_year_max == 2020
    assert t.format_legal is None

    t2 = normalize_time_period(format_legal="modern")
    assert t2 is not None
    assert t2.format_legal == "modern"


def test_time_period_format_validation() -> None:
    with pytest.raises(ValueError, match="format_legal"):
        TimePeriodConstraint(format_legal="invalid_format")


def test_design_params_scryfall_pauper() -> None:
    params = build_design_params(rarity="pauper")
    assert params.rarity == RarityConstraint.PAUPER
    assert params.to_scryfall_query() == "r:common"


def test_design_params_scryfall_peasant() -> None:
    params = build_design_params(rarity="peasant")
    assert params.rarity == RarityConstraint.PEASANT
    q = params.to_scryfall_query()
    assert "r:common" in q and "r:uncommon" in q and "or" in q


def test_design_params_scryfall_time() -> None:
    params = build_design_params(
        release_year_min=2010,
        release_year_max=2020,
    )
    assert params.time_period is not None
    assert "year>=2010" in params.to_scryfall_query()
    assert "year<=2020" in params.to_scryfall_query()


def test_design_params_scryfall_format_legal() -> None:
    params = build_design_params(format_legal="modern")
    assert params.time_period is not None
    assert params.time_period.format_legal == "modern"
    assert "f:modern" in params.to_scryfall_query()


def test_design_params_size_clamp() -> None:
    params = build_design_params(size=0)
    assert params.size >= 1
    params2 = build_design_params(size=3000)
    assert params2.size <= 2000


def test_load_archetypes() -> None:
    archetypes = load_archetypes()
    # With config in repo, we should have entries
    assert isinstance(archetypes, list)
    if archetypes:
        first = archetypes[0]
        assert "id" in first
        assert "name" in first
        assert "color_pairs" in first


def test_get_archetype_ids() -> None:
    ids = get_archetype_ids()
    assert isinstance(ids, list)
    if ids:
        assert all(isinstance(i, str) for i in ids)
