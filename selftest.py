"""End-to-end self-test. Offline, deterministic, no network, no LLM calls.

Exercises the real scanning math and the real paper-trading simulator against
the bundled sample snapshots, and checks the reporter with a canned model
reply instead of ever calling an actual LLM. Prints "SELFTEST PASS" only if
every check below passes.
"""
import math
import sys

import config
import market_client
import reporter
import scanner
import simulator

CHECKS_RUN = 0


def check(name: str, condition: bool) -> None:
    global CHECKS_RUN
    CHECKS_RUN += 1
    if not condition:
        print(f"FAILED: {name}")
        sys.exit(1)


def close(a: float, b: float, tol: float = 1e-6) -> bool:
    return math.isclose(a, b, abs_tol=tol)


# --- clearly-labelled canned model reply. never calls a real LLM. ---
def CANNED_MODEL_REPLY(prompt: str) -> str:
    return "CANNED REPLY: edges are consistent with the fee-adjusted thresholds in the data."


def main() -> None:
    # --- 1. bundled sample data loads and has the shape we expect ---
    markets = market_client.load_sample_markets()
    check("sample markets count", len(markets) == 4)

    event_pairs = market_client.load_sample_event_pairs()
    check("sample event pairs count", len(event_pairs) == 3)

    offline_markets, offline_source = market_client.get_intramarket_snapshot(use_live=False)
    check("offline snapshot is labelled sample", offline_source == "sample")
    check("offline snapshot matches sample file", offline_markets == markets)

    # --- 2. intramarket scanner finds exactly the two real discrepancies ---
    intramarket = scanner.find_intramarket_opportunities(markets, config.FEE_RATE, config.MIN_EDGE)
    intramarket_by_label = {o["label"].split(" ")[0]: o for o in intramarket}
    check("intramarket flags exactly 2 opportunities", len(intramarket) == 2)
    check("FED-DEC-CUT not flagged (overpriced, sum > 1)",
          not any("FED-DEC-CUT" in o["label"] for o in intramarket))
    check("CPI-JAN-HIGH not flagged (sums to exactly 1)",
          not any("CPI-JAN-HIGH" in o["label"] for o in intramarket))
    lakers = next(o for o in intramarket if "poly-123" in o["label"])
    check("lakers cost matches hand calc", close(lakers["cost_per_share"], 0.93))
    check("lakers edge matches hand calc", close(lakers["edge"], 0.07))
    check("lakers net edge matches hand calc", close(lakers["net_edge"], 0.07 - 0.02 * 0.93))
    recession_intra = next(o for o in intramarket if "poly-456" in o["label"])
    check("recession (intramarket) cost matches hand calc", close(recession_intra["cost_per_share"], 0.95))
    check("recession (intramarket) edge matches hand calc", close(recession_intra["edge"], 0.05))

    # --- 3. crossplatform scanner finds exactly the two real discrepancies ---
    crossplatform = scanner.find_crossplatform_opportunities(event_pairs, config.FEE_RATE, config.MIN_EDGE)
    check("crossplatform flags exactly 2 opportunities", len(crossplatform) == 2)
    check("lakers-title (no real edge) not flagged",
          not any("lakers-title" in o["label"] for o in crossplatform))
    fed = next(o for o in crossplatform if "fed-jan-cut" in o["label"])
    check("fed-jan-cut picks the cheaper combo", close(fed["cost_per_share"], 0.96))
    check("fed-jan-cut edge matches hand calc", close(fed["edge"], 0.04))
    check("fed-jan-cut legs are kalshi-yes + polymarket-no",
          {(leg["platform"], leg["side"]) for leg in fed["legs"]} == {("kalshi", "yes"), ("polymarket", "no")})
    recession_cross = next(o for o in crossplatform if "recession-2027" in o["label"])
    check("recession-2027 picks the cheaper combo", close(recession_cross["cost_per_share"], 0.86))
    check("recession-2027 edge matches hand calc", close(recession_cross["edge"], 0.14))

    opportunities = intramarket + crossplatform
    check("4 total opportunities flagged across both scans", len(opportunities) == 4)

    # --- 4. simulator: deterministic, fee-correct, pnl-correct, bankroll-correct ---
    bankroll = 1000.0
    ledger, ending_bankroll = simulator.simulate(opportunities, bankroll=bankroll, seed=42)
    check("every flagged opportunity was affordable and traded", len(ledger) == 4)

    opp_by_label = {o["label"]: o for o in opportunities}
    running_bankroll = bankroll
    for row in ledger:
        opp = opp_by_label[row["label"]]
        check(f"{row['label']}: full 50-share size ($1000 bankroll easily affords it)", row["shares"] == 50)
        expected_fee = row["shares"] * opp["fee_per_share"]
        check(f"{row['label']}: fee matches shares * fee_per_share", close(row["fee_total"], expected_fee, 1e-3))
        check(f"{row['label']}: a trading fee was actually charged", row["fee_total"] > 0)

        if row["status"] == "filled":
            expected_pnl = row["shares"] * opp["edge"] - expected_fee
        elif row["status"] == "unfilled_hedge":
            min_leg_price = min(leg["price"] for leg in opp["legs"])
            expected_pnl = -(row["shares"] * min_leg_price * config.ADVERSE_MOVE_ON_UNFILLED) - expected_fee
            check(f"{row['label']}: an unfilled hedge actually lost money", row["pnl"] < 0)
        else:
            check(f"{row['label']}: unknown status {row['status']}", False)
            expected_pnl = None
        check(f"{row['label']}: pnl matches the {row['status']} formula", close(row["pnl"], expected_pnl, 1e-3))

        running_bankroll += row["pnl"]
        check(f"{row['label']}: bankroll_after matches running total", close(row["bankroll_after"], running_bankroll, 1e-3))

    check("simulate()'s returned ending bankroll matches the ledger's last entry",
          close(ending_bankroll, ledger[-1]["bankroll_after"], 1e-3))

    # --- 5. same seed is reproducible ---
    ledger_again, ending_again = simulator.simulate(opportunities, bankroll=bankroll, seed=42)
    check("same seed reproduces an identical ledger", ledger == ledger_again)
    check("same seed reproduces an identical ending bankroll", close(ending_bankroll, ending_again))

    # --- 6. the unfilled-order risk is live code, not dead code ---
    outcomes_seen = set()
    unfilled_seen = False
    for seed in range(60):
        run_ledger, _ = simulator.simulate(opportunities, bankroll=bankroll, seed=seed)
        statuses = tuple(row["status"] for row in run_ledger)
        outcomes_seen.add(statuses)
        if "unfilled_hedge" in statuses:
            unfilled_seen = True
    check("across 60 seeds, at least one run actually hits the unfilled-hedge branch", unfilled_seen)
    check("across 60 seeds, outcomes actually vary (randomness isn't a no-op)", len(outcomes_seen) > 1)

    # --- 7. report renders correctly, with a canned reply standing in for an LLM ---
    summary = reporter.build_summary("sample", opportunities, ledger, bankroll, ending_bankroll)
    check("summary flagged count", summary["flagged"] == 4)
    check("summary traded count matches ledger length", summary["traded"] == len(ledger))
    check("summary fees_paid matches ledger sum",
          close(summary["fees_paid"], sum(row["fee_total"] for row in ledger), 1e-3))
    check("summary bankroll bounds match simulate() output",
          close(summary["starting_bankroll"], bankroll) and close(summary["ending_bankroll"], ending_bankroll))

    report_with_narrative = reporter.render_report(summary, ledger, llm_call=CANNED_MODEL_REPLY)
    check("report embeds the canned narrative verbatim",
          "CANNED REPLY: edges are consistent" in report_with_narrative)
    check("report shows the bankroll line", f"${summary['starting_bankroll']}" in report_with_narrative)

    report_no_llm = reporter.render_report(summary, ledger, llm_call=None)
    check("report has no narrative line when no model is configured", "narrative:" not in report_no_llm)

    report_failed_llm = reporter.render_report(summary, ledger, llm_call=lambda prompt: "")
    check("an empty model reply is dropped, not printed as a blank narrative", "narrative:" not in report_failed_llm)

    print(f"ran {CHECKS_RUN} checks")
    print("SELFTEST PASS")


if __name__ == "__main__":
    main()
