"""Tunables for the scanner, the paper-trading simulator, and the optional LLM narrative."""
import os

# --- simulated money only. nothing in this project places a real order. ---
STARTING_BANKROLL = 1000.0
MAX_SHARES_PER_TRADE = 50

# trading fees, charged as a fraction of the dollars spent on each leg of a pair.
# real platform fee schedules vary by market and change over time; this is a flat
# stand-in so the simulator always nets out something lower than the raw edge.
FEE_RATE = 0.02

# minimum edge (post-fee, per $1 of combined cost) before the simulator will bother
# "trading" an opportunity at all.
MIN_EDGE = 0.01

# real arbitrage legs sometimes don't both fill before the price moves. this is the
# modeled probability that the second leg of a pair fails to land after the first
# one did, leaving a naked, unhedged position.
UNFILLED_PROBABILITY = 0.12

# fraction of the filled leg's notional assumed lost when the hedge doesn't land.
ADVERSE_MOVE_ON_UNFILLED = 0.35

# public, keyless market-data endpoints. no account, no key, read-only.
POLYMARKET_GAMMA_URL = "https://gamma-api.polymarket.com/markets"
KALSHI_MARKETS_URL = "https://api.elections.kalshi.com/trade-api/v2/markets"
HTTP_TIMEOUT_SECONDS = 6

# Kalshi's unfiltered market feed is dominated by thousands of auto-generated
# multivariate combo markets with placeholder pricing, not tradable single
# questions. Asking for a few evergreen series by name sidesteps that noise.
KALSHI_SERIES_TICKERS = ["KXFED", "KXCPIYOY", "KXHIGHNY", "KXHIGHCHI", "KXBTCD", "KXNFLGAME"]

# optional local/open LLM for turning the numeric report into a short narrative.
# defaults point at a local Ollama; everything else works fine with none of this set.
FORGE_ENDPOINT = os.environ.get("FORGE_ENDPOINT", "http://localhost:11434/v1/chat/completions")
FORGE_MODEL = os.environ.get("FORGE_MODEL", "llama3.2")
FORGE_API_KEY = os.environ.get("FORGE_API_KEY", "ollama")
