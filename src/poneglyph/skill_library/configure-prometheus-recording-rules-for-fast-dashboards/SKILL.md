---
name: configure-prometheus-recording-rules-for-fast-dashboards
description: "use this when Grafana dashboards or multi-window SLO alerts time out evaluating expensive `histogram_quantile` or high-cardinality `rate()` PromQL queries repeatedly and you want pre-computed Prometheus recording rules following official `level:metric:operations` naming. Not for raw one-off ad-hoc queries."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "observability, prometheus, promql, monitoring, performance"
  example-task: "Pre-compute `job:http_request_duration_seconds:p99_5m` and `job:http_requests:rate5m` every 30 s to reduce dashboard query latency."
---
# Configure Prometheus recording rules for fast dashboards

## When to use / not
- Use when the same heavy `rate()`, `sum by (...)`, or `histogram_quantile()` expression is queried frequently by dashboards, federation, or burn-rate alerts.
- Never create recording rules that preserve unbounded high-cardinality labels (like `user_id` or `request_id`)—that multiplies TSDB active series and blows up Prometheus RAM.

## Steps
1. **Identify the slowest, highest-fanout dashboard/alert queries:** inspect Prometheus query log (`query_log_file`) or Grafana query inspector for expressions scanning >10k series or taking >1–2 seconds.
2. **Follow Prometheus's canonical `level:metric:operations` naming convention:** name rules `<aggregation_level>:<metric_name>:<operations>`—dropping the `_total` suffix when taking a `rate()` per Prometheus best practices, e.g. `job:http_requests:rate5m` or `service_route:http_request_duration_seconds:p99_5m`.
3. **Drop unneeded labels cleanly with `sum by (...)` (never `without` blindly) and never average pre-computed quantiles:** for latency percentiles, record the aggregated `rate(http_request_duration_seconds_bucket[5m])` retaining `le` (`sum by (job, le)`), then compute `histogram_quantile(0.99, ...)` over the recorded bucket rates.
4. **Group rules with an explicit `interval` and validate with `promtool`:** put related rules in a YAML rule group (`interval: 30s`), validate syntax with `promtool check rules rules.yml` and unit-test math with `promtool test rules rules_test.yml`, then reload Prometheus (`/-/reload` or SIGHUP).
5. **Update dashboards and alerts to query the recorded series and monitor rule health:** check `prometheus_rule_group_last_duration_seconds` vs. `prometheus_rule_group_interval_seconds` AND `prometheus_rule_group_iterations_missed_total` to catch skipped evaluations.

## Pitfalls
- Recording `histogram_quantile()` per pod and then taking `avg()` across pods in Grafana—averaging quantiles is mathematically invalid; always aggregate `_bucket` rates first.
- Adding dozens of recording rules without dropping `instance`/`pod` labels, doubling Prometheus TSDB memory usage.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
