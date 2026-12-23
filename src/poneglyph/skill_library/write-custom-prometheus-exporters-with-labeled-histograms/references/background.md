# Write custom Prometheus exporters with labeled histograms: background

## Notes
Each label-value combination multiplies a classic histogram's series count by `(num_finite_buckets + 3)` (`_bucket` per finite bound plus `+Inf`, `_sum`, `_count`), so 10 finite buckets x 1,000 label combos = 13,000 series from one metric.

## Result format
Instrumented `/metrics` endpoint passing `promtool check metrics`, bounded label set documented, SLO-aligned histogram buckets, and zero heavy work on scrape.

## Failure cases
- `histogram_quantile(0.99, ...)` plateaus at the highest finite bucket boundary (in classic histograms, when the quantile falls in the `+Inf` bucket, Prometheus returns the highest finite `le` boundary rather than `+Inf`)—add higher finite buckets covering 2–3x your SLO.
- First error after deploy doesn't fire an `increase() > 0` alert—pre-initialize known error label tuples to 0 on startup so Prometheus scrapes a 0 baseline before the first increment.
- Scrape timeouts under load—decouple expensive external checks into a background goroutine/thread updating cached atomic gauges instead of running synchronously during `/metrics`.

## Sources (checked 2026-12-23)
- Prometheus Official Metric and Label Naming Best Practices: https://prometheus.io/docs/practices/naming/
- Prometheus Official Instrumentation & Cardinality Guidelines: https://prometheus.io/docs/practices/instrumentation/
- Prometheus Official Histograms and Summaries Guide & `histogram_quantile`: https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile
