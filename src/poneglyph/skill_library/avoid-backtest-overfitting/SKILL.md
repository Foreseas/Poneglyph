---
name: avoid-backtest-overfitting
description: "use this when testing a trading or investment rule on historical price data and deciding whether it really works: pre-registering the hypothesis and pass criteria, separating development and unseen test data, limiting reruns and parameter tweaks, accounting for costs, and assessing results with enough trades. Not for live trading signals or chart reading."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "finance, backtesting, overfitting, trading-strategy, out-of-sample, statistics"
  example-task: "A moving-average breakout rule looks great on three years of data; check whether it is overfitted."
---
# Avoid backtest overfitting

## When to use / not
- Use for evaluating rules on historical data before risking money.
- Not for daily chart analysis or trade execution.

## Steps
1. **Pre-register**: before running, write the hypothesis, markets, timeframe, entry/exit rules, costs, and pass criteria (minimum number of trades, max drawdown, profit factor). Save it with a date.
2. **Split data**: development period for building; a later, untouched test period (out-of-sample) for one final check. Optionally walk-forward windows.
3. **Count your attempts**: log every variant tried. Many variants on the same data will produce a winner by chance.
4. **No rescue tweaks**: adding filters only to get under a drawdown limit or above a target is curve fitting. If the rule fails the pre-set criteria, it fails.
5. **Enough trades**: justify the minimum sample size up front based on strategy frequency, return variance, regime coverage and trade dependence/autocorrelation (clustered or overlapping trades give far less independent evidence than raw trade count suggests).
6. **Realistic costs**: fees, spread, slippage, funding; test sensitivity to higher costs.
7. **Robustness**: small parameter changes should not flip results; check other markets and periods.
8. **Long and short separately**: a rule can work one way only.
9. **New data, new test**: after a failure, test a new idea only on data not used for the old one, or wait for fresh forward data.
10. **Name each round's script uniquely** and keep old results unchanged.

## Pitfalls
- Look-ahead bias: using information not available at the time (e.g. close price for an intrabar decision).
- Survivorship bias: only assets that still exist today.
- Past results do not guarantee future returns; no backtest makes trading safe.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
