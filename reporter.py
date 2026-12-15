"""Turns scan + simulation results into a report. The numbers are always the
deterministic template below; an LLM, if one is reachable, only adds a short
prose summary on top -- it never touches the math.
"""
from typing import Any, Callable, Dict, List, Optional

import requests

import config


def _default_llm_call(prompt: str) -> str:
    """Calls an OpenAI-compatible chat endpoint (Ollama by default). Returns ""
    on any failure so the report still prints without a local model running.
    """
    try:
        response = requests.post(
            config.FORGE_ENDPOINT,
            headers={"Authorization": f"Bearer {config.FORGE_API_KEY}"},
            json={
                "model": config.FORGE_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
            timeout=10,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return ""


def build_summary(source: str, opportunities: List[Dict[str, Any]], ledger: List[Dict[str, Any]],
                   starting_bankroll: float, ending_bankroll: float) -> Dict[str, Any]:
    filled = [row for row in ledger if row["status"] == "filled"]
    unfilled = [row for row in ledger if row["status"] == "unfilled_hedge"]
    return {
        "source": source,
        "scanned": len(opportunities),
        "flagged": len(opportunities),
        "traded": len(ledger),
        "filled": len(filled),
        "unfilled_hedge": len(unfilled),
        "fees_paid": round(sum(row["fee_total"] for row in ledger), 4),
        "starting_bankroll": round(starting_bankroll, 4),
        "ending_bankroll": round(ending_bankroll, 4),
        "net_change": round(ending_bankroll - starting_bankroll, 4),
    }


def render_report(summary: Dict[str, Any], ledger: List[Dict[str, Any]],
                   llm_call: Optional[Callable[[str], str]] = _default_llm_call) -> str:
    lines = [
        "AI MARKET SCANNER -- SIMULATED RUN (no real money, no real orders)",
        f"data source: {summary['source']}",
        f"opportunities flagged: {summary['flagged']}",
        f"trade pairs simulated: {summary['traded']} ({summary['filled']} filled, "
        f"{summary['unfilled_hedge']} lost a leg to an unfilled hedge)",
        f"fees paid: ${summary['fees_paid']}",
        f"bankroll: ${summary['starting_bankroll']} -> ${summary['ending_bankroll']} "
        f"({'+' if summary['net_change'] >= 0 else ''}{summary['net_change']})",
        "",
        "trade pairs:",
    ]
    for row in ledger:
        lines.append(
            f"  [{row['kind']}] {row['label']}: {row['shares']} shares @ {row['cost_per_share']:.3f}, "
            f"fee ${row['fee_total']}, {row['status']}, pnl {'+' if row['pnl'] >= 0 else ''}{row['pnl']}, "
            f"bankroll ${row['bankroll_after']}"
        )

    if llm_call is not None:
        prompt = (
            "You are summarizing a simulated prediction-market arbitrage scan. Numbers, "
            "two sentences max, no advice to trade real money. Data: " + str(summary)
        )
        narrative = llm_call(prompt)
        if narrative:
            lines.append("")
            lines.append("narrative: " + narrative)

    return "\n".join(lines)
