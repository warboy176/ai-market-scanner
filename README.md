<img src="cover.png" alt="ai-market-scanner" width="100%">

# ai-market-scanner

**Finds price gaps between YES and NO on prediction markets, and paper-trades them with fake money.**

An Instagram post made the rounds claiming a bot called "Astra 6.3" turned $1,000 into $4,681 in 72 hours by scanning
Kalshi and Polymarket for pricing gaps between opposing outcomes, instead of predicting market direction. That's a
real trading idea — prediction-market arbitrage — and the idea doesn't need a paid product or a mystery model behind
it. This is the open, runnable version: it finds the real gaps, charges itself real fees, simulates real order-fill
risk, and never touches a real dollar.

## What it does

- Pulls live, keyless market data from Polymarket's public Gamma API and a handful of Kalshi's public market series
  (Fed rate decisions, CPI, daily weather, BTC range, NFL), falling back to a bundled sample snapshot if either is
  unreachable.
- Scans for two kinds of opposing-outcome mispricing:
  - **intramarket**: one market's own YES ask + NO ask priced below $1 combined.
  - **crossplatform**: the same real-world question listed on both Kalshi and Polymarket (from a small, hand-curated
    sample list — see "honest limits" below), where buying YES on one and NO on the other costs less than $1 combined.
- Runs every flagged gap through a paper-trading simulator against a simulated bankroll: charges a trading fee on
  every leg, and — with a configurable probability — simulates the second leg of a pair failing to fill, which turns
  a "guaranteed" edge into a real loss.
- Prints a report of what it found and what the simulated money did.

## Run it

```
pip install -r requirements.txt
python3 main.py                 # live data where possible, sample data as fallback
python3 main.py --offline       # bundled sample data only, no network
python3 main.py --seed 42       # fix the RNG so the simulated run is reproducible
python3 selftest.py             # offline, deterministic, proves the math and the simulator
```

## What it is not

- Not a trading bot. It never places an order on Kalshi, Polymarket, or anywhere else — there is no code path that
  can touch a real account.
- Not "Astra 6.3," not a clone of anyone's proprietary system, and not a prediction model. It doesn't guess which way
  a market moves; it only compares prices that are already public.
- Not a performance claim generator. There are no profit numbers in this README because none of this touches real
  money — the simulator's output depends on the fee rate and fill-risk settings you choose.
- Not financial advice.

## The honest limits

- **Cross-platform matching is hand-curated, not live.** Matching "the same question" across two differently-worded,
  differently-structured exchanges is a hard NLP problem. This ships with a small sample list of matched events
  (`data/sample_event_pairs.json`) to demonstrate the math; it does not auto-discover new matches from the live feeds.
- **Kalshi's full market feed is mostly noise.** The unfiltered listing is dominated by thousands of auto-generated
  multivariate combo markets with placeholder pricing. This scanner only queries a handful of named, evergreen series
  to avoid that; it will miss real opportunities outside those series.
- **The fee and fill-risk numbers are configurable stand-ins**, not live, per-market numbers pulled from either
  exchange. Real fee schedules vary by market and change over time.
- **Ask-price spreads can be wide or stale** on thin markets, which can look like an "opportunity" that was never
  really tradable at that price. The scanner doesn't check order-book depth.
- A gap existing for a moment doesn't mean it survives the time it takes to place two orders on two different
  platforms — that's exactly what the fill-risk simulation is modeling.

## How it fits together

| File | Role |
|---|---|
| `main.py` | CLI entry point: wires the fetch, scan, simulate, and report steps together. |
| `config.py` | All the tunables — fees, fill-risk, bankroll, endpoints — in one place. |
| `market_client.py` | Fetches live market data from Polymarket and Kalshi, or loads the bundled sample. |
| `scanner.py` | The arbitrage math: finds intramarket and crossplatform opposing-outcome gaps. |
| `simulator.py` | Paper-trades flagged gaps against a simulated bankroll, with fees and fill risk. |
| `reporter.py` | Builds the printed report; optionally adds a short LLM narrative on top. |
| `data/sample_markets.json` | Frozen sample intramarket snapshot, used offline and by `selftest.py`. |
| `data/sample_event_pairs.json` | Hand-curated cross-platform event matches, used for the crossplatform demo. |
| `selftest.py` | Proves the scanner math and the simulator work, offline, with no network or LLM calls. |

Built by Warboy. Free, and it stays free.
