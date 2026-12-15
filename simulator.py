"""Paper-trading simulator. No real order is ever placed -- see README.

Takes the opportunities the scanner flagged and plays them against a
simulated bankroll, charging the configured fee on every leg and, with the
configured probability, failing to fill the second leg of a pair -- leaving
a naked, unhedged position that loses money. That failure mode is real and
is the main reason arbitrage edges on paper don't all survive contact with
live order books.
"""
import random
from typing import Any, Dict, List, Tuple

import config


def simulate(
    opportunities: List[Dict[str, Any]],
    bankroll: float,
    seed: int,
    max_shares_per_trade: int = config.MAX_SHARES_PER_TRADE,
    unfilled_probability: float = config.UNFILLED_PROBABILITY,
    adverse_move_on_unfilled: float = config.ADVERSE_MOVE_ON_UNFILLED,
) -> Tuple[List[Dict[str, Any]], float]:
    """Returns (ledger, ending_bankroll). Deterministic for a given seed."""
    rng = random.Random(seed)
    current_bankroll = bankroll
    ledger: List[Dict[str, Any]] = []

    for opp in sorted(opportunities, key=lambda o: o["net_edge"], reverse=True):
        cost_per_share = opp["cost_per_share"]
        if cost_per_share <= 0:
            continue
        affordable_shares = int(current_bankroll // cost_per_share)
        shares = min(max_shares_per_trade, affordable_shares)
        if shares <= 0:
            continue

        fee_total = shares * opp["fee_per_share"]
        unfilled = rng.random() < unfilled_probability

        if unfilled:
            # the cheaper leg filled first; the hedge never landed.
            filled_leg_price = min(leg["price"] for leg in opp["legs"])
            filled_leg_notional = shares * filled_leg_price
            pnl = -(filled_leg_notional * adverse_move_on_unfilled) - fee_total
            status = "unfilled_hedge"
        else:
            gross_profit = shares * opp["edge"]
            pnl = gross_profit - fee_total
            status = "filled"

        current_bankroll += pnl
        ledger.append({
            "label": opp["label"],
            "kind": opp["kind"],
            "shares": shares,
            "cost_per_share": cost_per_share,
            "fee_total": round(fee_total, 4),
            "status": status,
            "pnl": round(pnl, 4),
            "bankroll_after": round(current_bankroll, 4),
        })

    return ledger, current_bankroll
