---
name: write-custom-prometheus-exporters-with-labeled-histograms
description: "use this when exposing custom application metrics in Prometheus OpenMetrics format with safe low-cardinality labels and well-chosen histogram buckets. Not for writing PromQL recording rules or Alertmanager routing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "observability, prometheus, metrics, histograms, monitoring"
  example-task: "Instrument an HTTP worker service with a custom Prometheus counter and latency histogram while preventing label cardinality explosion."
---
# Write custom Prometheus exporters with labeled histograms

## When to use / not
- You are adding `/metrics` instrumentation to a service and need accurate latency percentiles (`histogram_quantile`) without blowing up TSDB memory.
- You want to log individual per-request user IDs or trace payloads (use structured logs or OpenTelemetry traces instead).

## Steps
1. Follow Prometheus metric naming conventions: `snake_case`, base SI units in the suffix (`_seconds`, `_bytes`, `_total` for counters), and one consistent unit per metric (never mix ms and seconds).
2. Calculate your total series budget across ALL label-value combinations times `(finite_buckets + 3)` (`_bucket`, `+Inf`, `_sum`, `_count`): use bounded route templates (`/users/:id`), HTTP method, and status class (`2xx`/`5xx`)—NEVER put `user_id`, `request_id`, IP addresses, raw URLs, or email addresses in labels.
3. Choose histogram buckets deliberately around your actual SLO thresholds (e.g., `[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]` seconds) or use Prometheus Native Histograms where supported—default buckets often miss sub-5ms or >10s tails.
4. Pre-initialize critical zero-value counter label tuples (`counter.WithLabelValues("5xx").Add(0)`) at startup—Prometheus can only detect the very first `0 -> 1` increase once a zero sample has already been scraped.
5. Verify `/metrics` output with `promtool check metrics` and confirm scrape latency stays fast (<100 ms) by reading in-memory counters rather than running heavy live DB queries inside the scrape handler.

## Pitfalls
- Putting unbounded values (`order_id`, full URL path with query params, client IP) into Prometheus labels, which crashes Prometheus RAM with millions of time series.
- Computing client-side `Summary` quantiles (p95/p99) and then trying to average them across multiple pods—quantiles cannot be mathematically aggregated; use `Histogram` buckets instead.
- Using a `Gauge` for monotonically increasing event counts instead of a `Counter`, losing process-restart reset handling in `rate()`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
