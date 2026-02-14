"""
Scryfall API client with optional file cache and rate limiting.

- GET /cards/named (exact or fuzzy)
- POST /cards/collection (up to 75 identifiers per request)
- Cache: one JSON file mapping normalized name -> card data
- Rate limit: delay between requests (default 100ms per Scryfall guidance)
"""

import json
import re
import time
from pathlib import Path
from typing import Any, Optional

import httpx

from .models import Card

SCRYFALL_API = "https://api.scryfall.com"
DEFAULT_HEADERS = {
    "User-Agent": "Cubie/1.0 (MTG cube assistant)",
    "Accept": "application/json",
}

# Max identifiers per POST /cards/collection
COLLECTION_BATCH_SIZE = 75


def _normalize_name_for_cache(name: str) -> str:
    """Lowercase, strip, collapse spaces for cache key."""
    return re.sub(r"\s+", " ", name.strip().lower())


class ScryfallClient:
    """Client for Scryfall API with optional file cache and rate limiting."""

    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        rate_limit_delay: float = 0.1,
        timeout: float = 30.0,
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.rate_limit_delay = rate_limit_delay
        self.timeout = timeout
        self._last_request_time = 0.0
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache_file = (self.cache_dir / "cards.json") if self.cache_dir else None
        self._cache: dict[str, dict[str, Any]] = {}
        self._load_cache()

    def _load_cache(self) -> None:
        if not self._cache_file or not self._cache_file.exists():
            return
        try:
            with open(self._cache_file, encoding="utf-8") as f:
                self._cache = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._cache = {}

    def _save_cache(self) -> None:
        if not self._cache_file:
            return
        try:
            with open(self._cache_file, "w", encoding="utf-8") as f:
                json.dump(self._cache, f, indent=0, ensure_ascii=False)
        except OSError:
            pass

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self._last_request_time = time.monotonic()

    def _get_cached(self, key: str) -> Optional[dict[str, Any]]:
        if not self._cache:
            return None
        return self._cache.get(key)

    def _set_cached(self, key: str, data: dict[str, Any]) -> None:
        if self._cache_file is None:
            return
        self._cache[key] = data
        self._save_cache()

    def get_card_by_name(
        self,
        name: str,
        exact: bool = True,
        set_code: Optional[str] = None,
    ) -> Optional[Card]:
        """
        Fetch a single card by name. Uses cache when available.
        exact=True uses ?exact=; exact=False uses ?fuzzy=.
        """
        if not name or not name.strip():
            return None
        key = _normalize_name_for_cache(name)
        if set_code:
            key = f"{key}::{set_code}"
        cached = self._get_cached(key)
        if cached is not None:
            return Card.from_scryfall(cached)

        self._throttle()
        params: dict[str, str] = {}
        if exact:
            params["exact"] = name.strip()
        else:
            params["fuzzy"] = name.strip()
        if set_code:
            params["set"] = set_code

        with httpx.Client(headers=DEFAULT_HEADERS, timeout=self.timeout) as client:
            r = client.get(f"{SCRYFALL_API}/cards/named", params=params)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        data = r.json()
        if data.get("object") == "error":
            return None
        self._set_cached(key, data)
        return Card.from_scryfall(data)

    def get_cards_collection(
        self,
        identifiers: list[dict[str, str]],
    ) -> tuple[list[Card], list[dict[str, str]]]:
        """
        POST /cards/collection for up to 75 identifiers.
        identifiers: list of {"name": "Card Name"} or {"id": "..."}, etc.
        Returns (list of Card, list of not_found identifier dicts).
        """
        if not identifiers:
            return [], []
        # Scryfall returns cards in request order; not_found lists the identifiers that weren't found
        all_cards: list[Card] = []
        not_found: list[dict[str, str]] = []

        for i in range(0, len(identifiers), COLLECTION_BATCH_SIZE):
            batch = identifiers[i : i + COLLECTION_BATCH_SIZE]
            # Check cache for each; only request uncached
            to_fetch: list[dict[str, str]] = []
            to_fetch_indices: list[int] = []
            for idx, ident in enumerate(batch):
                name = ident.get("name")
                key = _normalize_name_for_cache(name) if name else None
                if key:
                    cached = self._get_cached(key)
                    if cached is not None:
                        all_cards.append(Card.from_scryfall(cached))
                        continue
                to_fetch.append(ident)
                to_fetch_indices.append(idx)

            if not to_fetch:
                continue

            self._throttle()
            with httpx.Client(headers=DEFAULT_HEADERS, timeout=self.timeout) as client:
                r = client.post(
                    f"{SCRYFALL_API}/cards/collection",
                    json={"identifiers": to_fetch},
                )
            r.raise_for_status()
            data = r.json()
            if data.get("object") == "error":
                # All batch failed? Treat as not_found
                not_found.extend(to_fetch)
                continue

            # data["data"] = list of cards; data["not_found"] = list of identifier objs
            for card_data in data.get("data", []):
                card = Card.from_scryfall(card_data)
                all_cards.append(card)
                name_key = _normalize_name_for_cache(card.name)
                self._set_cached(name_key, card_data)
            for nf in data.get("not_found", []):
                not_found.append(nf)

        return all_cards, not_found

    def resolve_names(
        self,
        names: list[str],
        use_fuzzy: bool = False,
    ) -> tuple[list[Card], list[str]]:
        """
        Resolve a list of card names to Card objects.
        Uses collection endpoint in batches of 75; falls back to named for not_found with fuzzy if requested.
        Returns (cards in order where found, list of names not found).
        """
        if not names:
            return [], []

        # Dedupe while preserving order; build identifiers
        seen: set[str] = set()
        unique_names: list[str] = []
        for n in names:
            normalized = _normalize_name_for_cache(n)
            if normalized in seen:
                continue
            seen.add(normalized)
            unique_names.append(n.strip() if n else "")

        unique_names = [x for x in unique_names if x]
        identifiers = [{"name": n} for n in unique_names]

        cards_by_name: dict[str, Card] = {}
        not_found_names: list[str] = []

        for i in range(0, len(identifiers), COLLECTION_BATCH_SIZE):
            batch_idents = identifiers[i : i + COLLECTION_BATCH_SIZE]
            batch_cards, batch_nf = self.get_cards_collection(batch_idents)
            for c in batch_cards:
                cards_by_name[_normalize_name_for_cache(c.name)] = c
            for nf in batch_nf:
                nf_name = nf.get("name", "")
                if nf_name:
                    not_found_names.append(nf_name)

        # Preserve original order; track not-found by normalized key
        ordered_cards: list[Card] = []
        nf_keys = {_normalize_name_for_cache(n) for n in not_found_names}
        for n in names:
            n = n.strip()
            if not n:
                continue
            key = _normalize_name_for_cache(n)
            if key in cards_by_name:
                ordered_cards.append(cards_by_name[key])
            else:
                if key not in nf_keys:
                    nf_keys.add(key)
                    not_found_names.append(n)
        return ordered_cards, not_found_names

    def search_cards(
        self,
        query: str,
        max_results: int = 2000,
        unique: str = "cards",
    ) -> list[Card]:
        """
        Paginate GET /cards/search and return up to max_results Card objects.
        query: Scryfall fulltext query (e.g. from DesignParams.to_scryfall_query()).
        unique: "cards" (default), "art", or "prints".
        """
        if not query.strip():
            # Empty query would return everything; require explicit filter
            return []
        all_cards: list[Card] = []
        page = 1
        per_page = 175
        with httpx.Client(headers=DEFAULT_HEADERS, timeout=self.timeout) as client:
            while len(all_cards) < max_results:
                self._throttle()
                r = client.get(
                    f"{SCRYFALL_API}/cards/search",
                    params={"q": query, "page": page, "unique": unique},
                )
                if r.status_code == 404:
                    break
                r.raise_for_status()
                data = r.json()
                if data.get("object") == "error":
                    break
                for card_data in data.get("data", []):
                    all_cards.append(Card.from_scryfall(card_data))
                    if len(all_cards) >= max_results:
                        break
                if not data.get("has_more", False):
                    break
                page += 1
        return all_cards
