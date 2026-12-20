# Avoid backtest overfitting: background

## Notes
Bailey, Borwein, López de Prado and Zhu (2014) showed how multiple testing inflates backtest performance ('probability of backtest overfitting'). Pre-registration and holdout data are the main defences.

## Result format
Pre-registration record, attempt log, results table for development vs test (trades, win rate, profit factor, max drawdown, costs) and a pass/fail verdict against the pre-set criteria.

## Failure cases
- Too few trades: verdict 'inconclusive', not 'works'.
- Test data accidentally used during development: declare it contaminated and get new data.
- Strategy depends on one parameter value: reject as fragile.

## Sources (checked 2026-12-17)
- Bailey et al. 2014, Pseudo-Mathematics and Financial Charlatanism, Notices of the AMS 61(5)
- López de Prado, Advances in Financial Machine Learning (2018), chapters on backtesting
- General operational and practitioner experience
