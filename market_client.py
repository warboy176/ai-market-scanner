"""Fetches market snapshots, live when possible, bundled sample data otherwise.

Two shapes of data flow through this module:

- "intramarket" snapshots: one row per market, with that market's own YES/NO
  ask prices. Fetched live, independently, from Kalshi and Polymarket's public
  (keyless) read endpoints.
- "event pair" snapshots: hand-curated matches where the same real-world
  question is listed on both platforms. There is no reliable keyless way to
  auto-match two differently-worded markets across two exchanges, so this is
  always read from the bundled sample file -- see README "The honest limits".
"""
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import requests

import config

DATA_DIR = Path(__file__).parent / "data"
SAMPLE_MARKETS_PATH = DATA_DIR / "sample_markets.json"
SAMPLE_EVENT_PAIRS_PATH = DATA_DIR / "sample_event_pairs.json"


def _get_with_retry(url: str, params: Dict[str, Any]) -> requests.Response:
    """One GET, one retry, short timeout. Raises on final failure."""
    last_error = None
    for attempt in range(2):
        try:
            response = requests.get(url, params=params, timeout=config.HTTP_TIMEOUT_SECONDS)
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(0.5)
    raise last_error


def load_sample_markets() -> List[Dict[str, Any]]:
    data = json.loads(SAMPLE_MARKETS_PATH.read_text())
    return data["markets"]


def load_sample_event_pairs() -> List[Dict[str, Any]]:
    data = json.loads(SAMPLE_EVENT_PAIRS_PATH.read_text())
    return data["event_pairs"]


def fetch_live_polymarket_markets(limit: int = 20) -> List[Dict[str, Any]]:
    """Pulls a page of open markets from Polymarket's public Gamma API."""
    response = _get_with_retry(
        config.POLYMARKET_GAMMA_URL,
        params={"limit": limit, "active": "true", "closed": "false"},
    )
    rows = response.json()
    markets = []
    for row in rows:
        try:
            outcomes = json.loads(row["outcomes"]) if isinstance(row.get("outcomes"), str) else row.get("outcomes")
            prices = json.loads(row["outcomePrices"]) if isinstance(row.get("outcomePrices"), str) else row.get("outcomePrices")
            if not outcomes or not prices or len(outcomes) != 2:
                continue
            yes_idx = 0 if outcomes[0].lower().startswith("yes") else 1
            no_idx = 1 - yes_idx
            markets.append({
                "platform": "polymarket",
                "market_id": row.get("id") or row.get("slug"),
                "title": row.get("question", ""),
                "yes_ask": float(prices[yes_idx]),
                "no_ask": float(prices[no_idx]),
            })
        except (KeyError, ValueError, TypeError, IndexError):
            continue
    return markets


def fetch_live_kalshi_markets(limit: int = 20) -> List[Dict[str, Any]]:
    """Pulls open markets from a handful of evergreen Kalshi series.

    The unfiltered /markets feed is overwhelmingly auto-generated multivariate
    combo markets with meaningless placeholder pricing, so this asks for a
    few named series instead of the raw firehose.
    """
    markets = []
    per_series_limit = max(1, limit // len(config.KALSHI_SERIES_TICKERS))
    for series_ticker in config.KALSHI_SERIES_TICKERS:
        try:
            response = _get_with_retry(
                config.KALSHI_MARKETS_URL,
                params={"limit": per_series_limit, "status": "open", "series_ticker": series_ticker},
            )
        except requests.RequestException:
            continue
        rows = response.json().get("markets", [])
        for row in rows:
            try:
                if row.get("mve_collection_ticker"):
                    continue
                yes_ask = float(row.get("yes_ask_dollars") or 0)
                no_ask = float(row.get("no_ask_dollars") or 0)
                # 0 or 1 usually means no real quote (no liquidity), not a real price.
                if not (0 < yes_ask < 1) or not (0 < no_ask < 1):
                    continue
                markets.append({
                    "platform": "kalshi",
                    "market_id": row.get("ticker"),
                    "title": row.get("title", ""),
                    "yes_ask": yes_ask,
                    "no_ask": no_ask,
                })
            except (KeyError, ValueError, TypeError):
                continue
    return markets


def get_intramarket_snapshot(use_live: bool = True, limit: int = 20) -> Tuple[List[Dict[str, Any]], str]:
    """Returns (markets, source) where source is "live" or "sample"."""
    if not use_live:
        return load_sample_markets(), "sample"
    markets: List[Dict[str, Any]] = []
    live_ok = True
    for fetch in (fetch_live_polymarket_markets, fetch_live_kalshi_markets):
        try:
            markets.extend(fetch(limit=limit))
        except requests.RequestException:
            live_ok = False
    if live_ok and markets:
        return markets, "live"
    return load_sample_markets(), "sample"
