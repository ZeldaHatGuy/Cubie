# Cubie — Project Plan

Cubie is a Python-based assistant that helps Magic: The Gathering players **analyze existing cube lists** and **design new cubes** from parameters. Cubie has **built-in knowledge of cube design and archetypes** and supports user-defined constraints such as **Pauper**, **Peasant**, or **cards from a specific time period**.

---

## 1. Goals

| Goal | Description |
|------|-------------|
| **Analyze lists** | Take a cube list (text/URL/CSV) and suggest **edits**: cuts, additions, balance fixes, archetype tuning. |
| **Design from scratch** | Help design a cube by **parameters**: size, power level, theme, color balance, archetypes, budget, bans/restrictions. |
| **Export for Cube Cobra** | Export any list (analyzed or designed) as a **CSV** that the user can upload to [Cube Cobra](https://cubecobra.com) to manage and draft. |

---

## 2. Core Features

### 2.1 List analysis (existing cubes)

- **Input:** Paste list, link (e.g. Cube Cobra), or file (CSV/text).
- **Output:** Report + actionable suggestions.

**Analysis dimensions:**

| Dimension | What to check |
|-----------|----------------|
| **Mana curve** | Curve by color and CMC; spikes/gaps; ratio of early vs late game. |
| **Color balance** | Counts per color; gold vs mono; color-fixing (lands, rocks). |
| **Archetype support** | Identify supported archetypes (aggro, control, reanimator, etc.); count enablers/payoffs; flag under/over-supported. |
| **Redundancy** | Functional duplicates; slots that could be consolidated. |
| **Power band** | Consistency of power level; outliers that warp games. |
| **Synergy vs raw power** | Balance of “goodstuff” vs build-around/synergy. |
| **Format rules** | Singleton vs multiples; banned/restricted if applicable. |

**Suggested edits:**

- **Cuts:** Low-synergy, redundant, or curve/power outliers.
- **Adds:** Cards that fill gaps (curve, archetype, color) with optional filters (budget, reprints).
- **Swaps:** Replace X with Y with short reasoning.

### 2.2 Cube design (from parameters)

- **Input:** User parameters (see below).
- **Output:** Generated cube list (or multiple options) + short design notes + **Export CSV for Cube Cobra**.

**User parameters:** The user must be able to define the following (and Cubie applies them when designing or suggesting cards).

| Parameter | Examples / notes |
|-----------|------------------|
| **Size** | 360, 450, 540, 720. |
| **Rarity / format constraint** | **Pauper** (commons only), **Peasant** (commons + uncommons), or unrestricted (any rarity). These are first-class options, not just “power level.” |
| **Time period** | Restrict to cards from a **certain time period**, e.g. “Modern-legal,” “released 2010–2020,” “pre-2003,” “Pioneer card pool,” or “only sets from Innistrad block.” Implement via release date range and/or format legality. |
| **Power level** | Legacy, Vintage, Unpowered, Custom (when not constrained by Pauper/Peasant). |
| **Theme** | Tribal (e.g. Elves), block/set, commander-style, artifact-heavy, graveyard. |
| **Archetypes** | Which to support (e.g. reanimator, tokens, spells matter). |
| **Color balance** | Equal, slight skew, or “no blue” style constraints. |
| **Budget** | Max price per card or total; proxy-friendly vs real only. |
| **Restrictions** | Banned list, no RL, no silver-border, etc. |
| **Draft style** | Normal draft, sealed, 2–8 players. |

Rarity and time-period filters are **hard constraints** on the card pool (e.g. Scryfall `r:common` for Pauper, `released>=2010` for date range); power level and theme guide selection within that pool.

**Design flow:**

1. Validate and normalize parameters.
2. Use constraints to query/filter card pool (e.g. via Scryfall).
3. Build list by: curve targets, color slots, archetype slots, then fill.
4. Optionally run the same “analyze list” logic on the generated list and iterate.

---

## 3. Agent knowledge: cube & archetypes

Cubie has **built-in understanding** of cube and archetypes so it can analyze and design without the user explaining basics. This is used for analysis labels, design slot-filling, and LLM prompts.

**Cube basics (baked in):**

- What a cube is (curated draft set), typical sizes (360, 540, 720), singleton vs multiples.
- Importance of mana curve, color balance, and color-fixing.
- Tension between “goodstuff” and synergy/archetypes; need for multiple viable draft strategies.

**Archetypes (baked in):**

- A defined set of **common cube archetypes** Cubie recognizes and can support: e.g. aggro (W/x, R/x), midrange goodstuff, control (draw-go, tap-out), reanimator, spells matter / prowess, tokens / go-wide, +1/+1 counters, artifact synergies, graveyard value, ramp / big mana, blink/flicker, sacrifice, tribal (optional list). For each: typical enablers, payoffs, and color pairs.
- Stored in **config** (e.g. `config/archetypes.yaml` or `config/cube_knowledge.md`) and/or in **system prompts** so the LLM and the design logic share the same vocabulary.
- Analysis uses this to tag cards and count “archetype support”; design uses it to fill slots per archetype.

**Parameter → card pool:**

- **Pauper** → Scryfall: `r:common` (or equivalent).
- **Peasant** → Scryfall: `r:common or r:uncommon` (or two queries merged).
- **Time period** → Scryfall: `released>=YYYY`, `released<=YYYY`, and/or `legal:modern`, `legal:pioneer`, etc. Support at least “release year range” and optionally “format legality.”
- Combine with theme/archetype so suggestions and generated lists respect the user’s constraints.

Implementing this means: (1) a small **knowledge module** or config that defines archetypes and cube basics; (2) **parameter normalization** that maps “Pauper,” “Peasant,” “only cards from 2015–2020” into Scryfall (and internal) filters; (3) prompts that inject this knowledge so the LLM speaks in terms of cube and archetypes.

---

## 4. Technical Architecture

### 4.1 Data: Scryfall API

- **Source:** [Scryfall API](https://scryfall.com/docs/api) (free, no API key).
- **Use for:** Card metadata, legality, prices, images, search by name/type/color/CMC/text.
- **Important:** Respect rate limits; cache card data locally for cube-sized workloads.

**Relevant endpoints:**

- `GET /cards/named` — exact name.
- `GET /cards/search` — query. Use for filtering by: rarity (`r:common`, `r:uncommon`), release date (`released>=2010`, `released<=2020`), format (`legal:modern`, `legal:pioneer`), CMC, color, type, etc.
- `POST /cards/collection` — batch by names/IDs (up to 75 per request).

**Query examples for user parameters:**

- Pauper: `r:common`
- Peasant: combine results for `r:common` and `r:uncommon` (or single query if supported)
- Time period: `released>=2005 released<=2015`; or use `legal:modern` / `legal:pioneer` for format-based pools

### 4.2 Cube Cobra: import & export

- **Import:** Cube Cobra list as input (URL or exported CSV) for analysis — check for public API or documented CSV/list format.
- **Export (required):** Generate a **CSV that Cube Cobra can import** so users can upload the designed/edited list. Cube Cobra’s CSV format includes columns such as: **name** (required), CMC, Type, Color, Set, Collector Number, Rarity, Color Category, status, Finish, maybeboard, **image URL**, image Back URL, tags, Notes, MTGO ID. We should output at least **name**; add **image URL** (from Scryfall) and optionally CMC/Type/Color/Set so Cube Cobra can display cards correctly. Implement an `export_csv_cubecobra(card_list)` (or similar) in the cube/ or data/ layer and expose it in the API and CLI.

### 4.3 AI / LLM role

- **Structured analysis:** Python does curve, counts, archetype detection (rules/heuristics).
- **LLM:** Interpret results, write prose, suggest specific card names for adds/swaps, explain “why,” and handle fuzzy theme/archetype language from the user.
- **Design mode:** LLM + rules: e.g. “suggest 10 reanimator enablers for legacy power” → Scryfall search → filter → LLM ranks or picks.

**Stack:**

- **Backend:** Python 3.10+, **FastAPI** (API + serve web UI).
- **Card data:** `httpx` or `aiohttp` for Scryfall; local SQLite or JSON cache.
- **LLM:** OpenAI API, Anthropic, or local (Ollama) via a single “adapter” so you can swap providers.
- **Web UI:** Small frontend — see §4.4 below.

### 4.4 Web UI (small)

- **Goal:** Simple browser interface for “Analyze list” and “Design cube” without installing CLI tools.
- **Backend:** FastAPI serves static frontend and exposes JSON API; same `cube/` and `ai/` logic as CLI.
- **Frontend:** Minimal — vanilla HTML/CSS/JS, or a single lightweight framework (e.g. Alpine.js or Petite-Vue) for reactivity. No build step required for v1, or a minimal Vite setup if you prefer.
- **Hosting:** Run with `uvicorn`; optional Docker later.

**Pages / flows:**

| Page | Purpose |
|------|--------|
| **Home** | Links or tabs to “Analyze a list” and “Design a cube”. |
| **Analyze** | Textarea (paste list) or file upload; “Analyze” button → loading → report + suggestions (expandable sections, optional card images via Scryfall URLs). |
| **Design** | Form: **size; rarity/format (Pauper / Peasant / Any); time period** (e.g. year range or format); power level, theme, archetypes, budget, etc. → “Generate” → loading → generated list + notes; **“Export CSV for Cube Cobra”** button. |

**Export in UI:**

- **Analyze page:** After analysis, offer **“Export list as CSV (Cube Cobra)”** so the user can upload the current list (or an edited version they paste back) to Cube Cobra.
- **Design page:** After generating a list, offer **“Download CSV for Cube Cobra”** to get a ready-to-upload file.

**UI scope (keep it small):**

- No auth or user accounts.
- No persistence of cubes in DB (optional: browser `localStorage` for draft params or last list).
- Report and suggestions are read-only; edits are copy-paste or export, not in-place editing of a stored cube.

---

## 5. Suggested Project Structure

```text
cubie/
├── README.md
├── pyproject.toml or requirements.txt
├── .env.example                    # API keys, config
│
├── src/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app entrypoint (mounts API + static)
│   │
│   ├── data/
│   │   ├── __init__.py
│   │   ├── scryfall.py             # Scryfall client + caching
│   │   └── models.py               # Card, CubeList, etc.
│   │
│   ├── cube/
│   │   ├── __init__.py
│   │   ├── parser.py               # Parse list (text, CSV, URL)
│   │   ├── analyzer.py             # Curve, colors, archetypes
│   │   ├── metrics.py              # Power band, redundancy, etc.
│   │   ├── design.py               # Build cube from parameters
│   │   └── export_csv.py           # Export list as Cube Cobra–compatible CSV
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── llm.py                  # LLM adapter (OpenAI/Anthropic/Ollama)
│   │   ├── prompts.py              # Analysis + design prompts
│   │   └── suggestions.py          # Turn analysis + LLM into edits
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py               # FastAPI routers: /api/analyze, /api/design, /api/export-csv
│   │   └── schemas.py              # Pydantic request/response models
│   │
│   └── cli/
│       ├── __init__.py
│       ├── analyze.py              # “analyze this list” (CLI)
│       └── design.py               # “design a cube with these params” (CLI)
│
├── static/                         # Web UI assets (served by FastAPI)
│   ├── index.html                  # Home: Analyze | Design
│   ├── analyze.html                # Paste list / upload → report
│   ├── design.html                 # Params form → generated list
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── analyze.js
│       └── design.js
│
├── tests/
│   ├── test_parser.py
│   ├── test_analyzer.py
│   └── test_scryfall.py
│
└── config/
    ├── archetypes.yaml             # Archetype definitions (enablers, payoffs, color pairs)
    └── cube_knowledge.md           # Optional: short doc on cube basics for prompts / docs
```

---

## 6. Phases / Milestones

| Phase | Scope | Outcome |
|-------|--------|--------|
| **1. Data & parsing** | Scryfall client, cache, list parser (paste + CSV) | Can load any cube list and resolve names to card objects. |
| **2. Agent knowledge** | Add `config/archetypes.yaml` (and optional `cube_knowledge.md`); parameter normalizer: Pauper/Peasant/time period → Scryfall filters | Agent has shared cube/archetype definitions; design can restrict by rarity and date. |
| **3. Analysis (no AI)** | Curve, color balance, CMC distribution, basic counts | Report: curve, color pie, size; no suggestions yet. |
| **4. Archetypes & metrics** | Use config to tag archetypes; redundancy; power band heuristics | Report includes “archetype support” and “possible cuts.” |
| **5. LLM integration** | Prompts that take analysis JSON + card list + cube/archetype knowledge; suggest cuts/adds/swaps | Human-readable suggestions with reasoning. |
| **6. Design mode** | Parameter schema (incl. Pauper/Peasant/time period) → Scryfall queries → slot filling + optional LLM | Generated cube list respecting rarity and time constraints. |
| **7. Web UI** | FastAPI static mount + `/api/analyze`, `/api/design`; Design form includes **Pauper / Peasant / time period**; Export CSV on both pages | Use the app in the browser; download Cube Cobra–ready CSV. |
| **8. Polish** | CLI flags, Cube Cobra CSV export in CLI; config file for params | Usable end-to-end: CLI + web; CSV uploadable to Cube Cobra. |

---

## 7. Open Decisions

- **Interface:** CLI + **small web UI** (FastAPI + static HTML/JS).
- **Cube Cobra:** Import from URL vs paste-only for v1?
- **Archetypes:** **Fixed config** (`archetypes.yaml`) for a shared list of archetypes Cubie knows; LLM can still infer presence in a list from card text.
- **Budget:** Use Scryfall prices (USD) and filter by price in design/analysis?
- **LLM provider:** Start with one (e.g. OpenAI) or abstract from day one?

---

## 8. Next Steps

1. **Validate plan:** Adjust features or phases to match how you play cube (e.g. only 360 unpowered, or only Pauper).
2. **Scaffold repo:** Create `cubie` with the structure above and `requirements.txt` (e.g. `fastapi`, `uvicorn`, `httpx`, `pydantic`, `python-dotenv`).
3. **Phase 1:** Implement Scryfall client + cache and a parser that turns “one card per line” (and optionally CSV) into a list of card names, then resolve via Scryfall.
4. **Phase 2 (Agent knowledge):** Add `config/archetypes.yaml` and a parameter normalizer that maps Pauper/Peasant/time period to Scryfall query fragments.
5. **Phase 7 (Web UI):** Add `api/routes.py` and `static/`; Design form includes Pauper, Peasant, and time-period options; run with `uvicorn`.

If you want to prioritize the web UI earlier, the API routes can be stubbed to return mock analysis/design until the core logic is implemented.
