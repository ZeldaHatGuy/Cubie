"""
Cubie CLI: analyze and design subcommands with optional CSV export.

Usage:
  python -m src.cli analyze [--file LIST.txt] [--format auto|text|csv] [--no-suggestions] [--output-csv cube.csv]
  python -m src.cli design [--size 360] [--rarity pauper] [--config params.yaml] [--output-csv cube.csv] [--seed 42]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Load .env so OPENAI_API_KEY is available for suggestions
from dotenv import load_dotenv
_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(_env_path)


def cmd_analyze(args: argparse.Namespace) -> int:
    from src.cube import load_and_resolve, analyze, export_cube_to_csv
    from src.data import ScryfallClient
    from src.ai import get_suggestions

    if args.file and args.file != "-":
        list_text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    else:
        list_text = sys.stdin.read()

    if not list_text.strip():
        print("Error: empty list. Pass a file path or pipe a list.", file=sys.stderr)
        return 1

    client = ScryfallClient()
    cube_list = load_and_resolve(list_text, client=client, format=args.format)
    report = analyze(cube_list)

    print(json.dumps(report.to_dict(), indent=2))
    if cube_list.not_found:
        print("\nNot found:", ", ".join(cube_list.not_found), file=sys.stderr)

    if args.suggestions:
        result = get_suggestions(report, cube_list)
        if result.success:
            print("\n--- Suggestions ---\n", result.text)
        elif result.error:
            print("\nSuggestions skipped:", result.error, file=sys.stderr)

    if args.output_csv:
        csv_str = export_cube_to_csv(cube_list.cards)
        Path(args.output_csv).write_text(csv_str, encoding="utf-8")
        print(f"\nExported {len(cube_list.cards)} cards to {args.output_csv}", file=sys.stderr)

    return 0


def cmd_design(args: argparse.Namespace) -> int:
    from src.cube import build_design_params, design_cube, export_cube_to_csv, load_design_params_from_file
    from src.data import ScryfallClient

    # Config file base; CLI flags override
    overrides: dict = {}
    if getattr(args, "config", None) and Path(args.config).exists():
        overrides = {k: v for k, v in load_design_params_from_file(Path(args.config)).items() if v is not None}
    size = args.size if args.size is not None else overrides.get("size", 360)
    rarity = args.rarity if args.rarity is not None else overrides.get("rarity")
    release_year_min = args.release_year_min if args.release_year_min is not None else overrides.get("release_year_min")
    release_year_max = args.release_year_max if args.release_year_max is not None else overrides.get("release_year_max")
    format_legal = args.format_legal if args.format_legal is not None else overrides.get("format_legal")
    seed = args.seed if args.seed is not None else overrides.get("seed")

    params = build_design_params(
        size=size,
        rarity=rarity,
        release_year_min=release_year_min,
        release_year_max=release_year_max,
        format_legal=format_legal,
    )

    client = ScryfallClient()
    cube_list = design_cube(params, client, seed=seed)

    for c in cube_list.cards:
        print(c.name)
    if cube_list.not_found:
        print("\nNot found:", ", ".join(cube_list.not_found), file=sys.stderr)

    if args.output_csv:
        csv_str = export_cube_to_csv(cube_list.cards)
        Path(args.output_csv).write_text(csv_str, encoding="utf-8")
        print(f"\nExported {len(cube_list.cards)} cards to {args.output_csv}", file=sys.stderr)

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="cubie",
        description="Cubie: analyze and design MTG cubes. Export to Cube Cobra CSV.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, help="analyze | design")

    # analyze
    ap = subparsers.add_parser("analyze", help="Parse and analyze a cube list")
    ap.add_argument("--file", "-f", help="Path to list file (default: read from stdin)")
    ap.add_argument("--format", choices=["auto", "text", "csv"], default="auto", help="List format")
    ap.add_argument("--no-suggestions", action="store_true", help="Skip LLM suggestions (no API key needed)")
    ap.add_argument("--output-csv", "-o", help="Write Cube Cobra–compatible CSV to this path")
    ap.set_defaults(suggestions=True)

    # design
    dp = subparsers.add_parser("design", help="Generate a cube list from parameters")
    dp.add_argument("--size", "-n", type=int, default=None, help="Cube size (default: 360)")
    dp.add_argument("--rarity", "-r", choices=["any", "pauper", "peasant"], default=None)
    dp.add_argument("--release-year-min", type=int, default=None, help="Min release year")
    dp.add_argument("--release-year-max", type=int, default=None, help="Max release year")
    dp.add_argument("--format-legal", default=None, help="e.g. modern, pioneer")
    dp.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    dp.add_argument("--config", "-c", help="Path to YAML file with design params (overridden by flags)")
    dp.add_argument("--output-csv", "-o", help="Write Cube Cobra–compatible CSV to this path")

    args = parser.parse_args()
    if args.command == "analyze":
        if getattr(args, "no_suggestions", False):
            args.suggestions = False
        return cmd_analyze(args)
    if args.command == "design":
        return cmd_design(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
