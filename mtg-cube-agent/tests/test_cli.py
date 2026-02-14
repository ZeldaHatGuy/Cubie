"""Tests for CLI (help and config loading)."""

import sys
from io import StringIO
from pathlib import Path

import pytest


def test_cli_help() -> None:
    from src.cli.main import main
    old = sys.argv
    sys.argv = ["cubie", "analyze", "--help"]
    try:
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 0
    finally:
        sys.argv = old


def test_cli_design_help() -> None:
    from src.cli.main import main
    old = sys.argv
    sys.argv = ["cubie", "design", "--help"]
    try:
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 0
    finally:
        sys.argv = old


def test_load_design_params_from_file(tmp_path: Path) -> None:
    from src.cube import load_design_params_from_file, build_design_params
    config = tmp_path / "params.yaml"
    config.write_text("size: 540\nrarity: pauper\nformat_legal: modern\n")
    params_dict = load_design_params_from_file(config)
    assert params_dict["size"] == 540
    assert params_dict["rarity"] == "pauper"
    assert params_dict["format_legal"] == "modern"
    params = build_design_params(**{k: v for k, v in params_dict.items() if v is not None})
    assert params.size == 540
    assert params.rarity.value == "pauper"
    assert params.time_period and params.time_period.format_legal == "modern"
