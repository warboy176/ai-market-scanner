# The "Astra 6.3" prediction-market arbitrage scanner, rebuilt free and open

An Instagram post went around claiming a bot called Astra 6.3 turned $1,000 into $4,681 in 72 hours by scanning
Kalshi and Polymarket for pricing gaps between opposing outcomes — YES and NO on the same question — instead of
predicting which way the market moves. The idea underneath that post is real and it's not proprietary: prediction
markets price YES and NO shares independently, and when the two don't add up to $1, there's a gap. You don't need a
paid product, a mystery model name, or a "guide" gated behind a comment to use it.

So I built the real thing and gave it away. `ai-market-scanner` pulls live, keyless market data from Polymarket and
a handful of Kalshi's public series, finds those YES/NO gaps — both within a single market and, for a small
hand-curated set of matched events, across both platforms — and runs every gap through a paper-trading simulator.
That simulator charges itself a trading fee on every leg and, on a configurable schedule, simulates the second leg
of a pair failing to fill, which is the single biggest reason "guaranteed" arbitrage edges don't survive contact with
real order books.

What it is not: a trading bot. It never places a real order anywhere, and it never touches real money. It's also not
a clone of Astra, and not a prediction model — it only compares prices that are already public.

Code, data, and the self-test that proves it works: https://github.com/warboy176/ai-market-scanner

If the cross-platform matching turns out to be worth doing properly — real event-matching instead of a hand-curated
list, live fee schedules instead of stand-ins — a V2 gets built. Paid only if it's worth building properly. Not
before.

Witness me.
