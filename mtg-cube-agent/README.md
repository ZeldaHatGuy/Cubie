# Cubie

**Cubie** is a small AI assistant for **Magic: The Gathering** cube: analyze existing lists and design new cubes from parameters (Pauper, Peasant, time period, archetypes, etc.). Export lists as CSV for [Cube Cobra](https://cubecobra.com).

## Features

- **Analyze** a cube list: curve, color balance, archetype support, suggestions (cuts/adds/swaps).
- **Design** a cube from parameters: size, rarity (Pauper / Peasant / Any), time period, theme, archetypes.
- **Export** lists as Cube Cobra–compatible CSV.
- **Built-in knowledge** of cube design and archetypes (see `config/archetypes.yaml` and `config/cube_knowledge.md`).

## Setup

```bash
cd cubie
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

### API key (required for AI suggestions only)

**To use AI suggestions** (cuts/adds/swaps on the Analyze page or via the API), you must provide **your own OpenAI API key**. The app does not include or share any key; it is only used on your machine to call OpenAI when you request suggestions.

1. Get an API key from [OpenAI](https://platform.openai.com/api-keys) (account and usage are your responsibility).
2. Copy `.env.example` to `.env` and set:
   ```bash
   OPENAI_API_KEY=sk-your-key-here
   ```
3. Run the app so it loads `.env` (e.g. `uvicorn src.main:app` after `pip install python-dotenv`). The key is read from the environment and never logged or sent anywhere except to OpenAI’s API.

**Without an API key**, analysis (curve, colors, archetype support, possible cuts) and design/export still work; only the optional “AI suggestions” feature is disabled.

## Usage

- **Parameter normalizer:** `from src.cube import build_design_params, load_archetypes`
- **Scryfall query from params:** `params = build_design_params(rarity="pauper", release_year_min=2010); params.to_scryfall_query()`
- **Load and resolve a cube list (Phase 1):**
  ```python
  from src.cube import load_and_resolve
  from src.data import ScryfallClient

  # Optional: cache to avoid re-fetching (e.g. cache_dir=Path(".scryfall_cache"))
  result = load_and_resolve("Lightning Bolt\nCounterspell\nSerra Angel")
  print(result.cards)      # list of Card objects
  print(result.not_found)  # names that couldn't be resolved
  ```
- **Parse only (no API):** `from src.cube import parse_list; names = parse_list(pasted_text, format="auto")`
- **Design a cube (Phase 6):**
  ```python
  from src.cube import build_design_params, design_cube
  from src.data import ScryfallClient

  params = build_design_params(size=360, rarity="pauper", format_legal="modern")
  client = ScryfallClient()
  cube_list = design_cube(params, client, seed=42)
  # cube_list.cards is a list of Card; export to CSV for Cube Cobra
  ```
- **Web app:** `uvicorn src.main:app --reload` (set `OPENAI_API_KEY` in `.env` for AI suggestions)

### CLI (Phase 8)

Run from the project root (so `src` and `config` are on the path):

```bash
# Analyze a list (from file or stdin); write report as JSON; optionally export CSV
python -m src.cli analyze --file mylist.txt --output-csv cube.csv
echo "Lightning Bolt\nCounterspell" | python -m src.cli analyze --no-suggestions

# Design a cube from parameters; print card names; optionally export CSV
python -m src.cli design --size 360 --rarity pauper --output-csv cube.csv
python -m src.cli design --config config/design_params.example.yaml -o cube.csv
```

**Analyze:** `--file` / `-f` (path to list), `--format` (auto|text|csv), `--no-suggestions` (skip LLM; no API key needed), `--output-csv` / `-o` (Cube Cobra CSV path).

**Design:** `--size` / `-n`, `--rarity` / `-r` (any|pauper|peasant), `--release-year-min`, `--release-year-max`, `--format-legal`, `--seed`, `--config` / `-c` (YAML file; flags override file), `--output-csv` / `-o`.

The CLI loads `.env` from the project root so `OPENAI_API_KEY` is used for suggestions when available.

## Project plan

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for goals, phases, and architecture.

## Config

- `config/archetypes.yaml` — Archetype definitions (enablers, payoffs, color pairs).
- `config/cube_knowledge.md` — Short cube basics for prompts/docs.
- `config/design_params.example.yaml` — Example design parameters for the CLI `design --config` option.
