"""CLI entry point. Scans for opposing-outcome price discrepancies, paper-trades
them against a simulated bankroll, and prints a report. Never places a real order.
"""
import argparse

import config
import market_client
import reporter
import scanner
import simulator


def run(use_live: bool, bankroll: float, seed: int) -> str:
    intramarket_markets, intramarket_source = market_client.get_intramarket_snapshot(use_live=use_live)
    event_pairs = market_client.load_sample_event_pairs()

    opportunities = scanner.find_intramarket_opportunities(intramarket_markets, config.FEE_RATE, config.MIN_EDGE)
    opportunities += scanner.find_crossplatform_opportunities(event_pairs, config.FEE_RATE, config.MIN_EDGE)

    ledger, ending_bankroll = simulator.simulate(opportunities, bankroll=bankroll, seed=seed)

    source = f"{intramarket_source}(intramarket)+sample(event pairs)"
    summary = reporter.build_summary(source, opportunities, ledger, bankroll, ending_bankroll)
    return reporter.render_report(summary, ledger)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="skip live fetch, use bundled sample data only")
    parser.add_argument("--bankroll", type=float, default=config.STARTING_BANKROLL)
    parser.add_argument("--seed", type=int, default=None, help="fix the RNG seed for a reproducible run")
    args = parser.parse_args()

    print(run(use_live=not args.offline, bankroll=args.bankroll, seed=args.seed))


if __name__ == "__main__":
    main()
