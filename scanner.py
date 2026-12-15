"""The actual arbitrage math.

A YES share and a NO share on the same real-world question are opposing
outcomes: exactly one of them pays out $1, the other pays $0. If you can buy
both for less than $1 combined, you are guaranteed to profit by (1 - cost)
per share regardless of which way the market resolves. That's the whole
trick behind "cross-platform arbitrage" -- it doesn't matter whether both
legs come from the same market or from two different platforms, the math is
identical.

Two shapes of opportunity:
  - intramarket: YES and NO ask prices from the *same* market on one platform.
  - crossplatform: YES ask from one platform's listing of an event, paired
    with the NO ask from a different platform's listing of the same event.
"""
from typing import Any, Dict, List


def _edge(cost_per_share: float, fee_rate: float) -> Dict[str, float]:
    edge = 1.0 - cost_per_share
    fee_per_share = fee_rate * cost_per_share
    net_edge = edge - fee_per_share
    return {"cost_per_share": cost_per_share, "edge": edge, "fee_per_share": fee_per_share, "net_edge": net_edge}


def find_intramarket_opportunities(
    markets: List[Dict[str, Any]], fee_rate: float, min_edge: float
) -> List[Dict[str, Any]]:
    opportunities = []
    for market in markets:
        cost = market["yes_ask"] + market["no_ask"]
        calc = _edge(cost, fee_rate)
        if calc["net_edge"] < min_edge:
            continue
        opportunities.append({
            "kind": "intramarket",
            "label": f"{market['platform']}:{market['market_id']} ({market.get('title', '')})",
            "legs": [
                {"platform": market["platform"], "side": "yes", "price": market["yes_ask"]},
                {"platform": market["platform"], "side": "no", "price": market["no_ask"]},
            ],
            **calc,
        })
    return opportunities


def find_crossplatform_opportunities(
    event_pairs: List[Dict[str, Any]], fee_rate: float, min_edge: float
) -> List[Dict[str, Any]]:
    opportunities = []
    for pair in event_pairs:
        kalshi = pair["kalshi"]
        polymarket = pair["polymarket"]
        # two ways to hedge across the two platforms; take whichever is cheaper.
        combo_a = kalshi["yes_ask"] + polymarket["no_ask"]
        combo_b = kalshi["no_ask"] + polymarket["yes_ask"]
        if combo_a <= combo_b:
            cost = combo_a
            legs = [
                {"platform": "kalshi", "side": "yes", "price": kalshi["yes_ask"]},
                {"platform": "polymarket", "side": "no", "price": polymarket["no_ask"]},
            ]
        else:
            cost = combo_b
            legs = [
                {"platform": "kalshi", "side": "no", "price": kalshi["no_ask"]},
                {"platform": "polymarket", "side": "yes", "price": polymarket["yes_ask"]},
            ]
        calc = _edge(cost, fee_rate)
        if calc["net_edge"] < min_edge:
            continue
        opportunities.append({
            "kind": "crossplatform",
            "label": f"{pair['event_id']} ({pair.get('title', '')})",
            "legs": legs,
            **calc,
        })
    return opportunities
