---
name: write-correct-promql-queries
description: "Use this when writing Prometheus queries for dashboards and alerts. Covers rate vs irate vs increase, rate-then-sum ordering, range window vs scrape interval, counter resets, absent() for missing data, offset and vector matching with on/ignoring, and recording rules."
metadata:
  version: "1.0.1"
  tags: "promql, prometheus, rate, alerting-rules, recording-rules, grafana, metrics-queries"
  example-task: "Our alert sum(rate(...)) fires randomly and the error ratio panel shows values over 100%. Fix the PromQL."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write correct promql queries

## Decision table

| Situation | Do |
| --- | --- |
| Per-second rate of a counter | rate(x_total[5m]) with window >= 4x scrape interval |
| Aggregate counters | sum by (job) (rate(x_total[5m])), never rate(sum(...)) |
| Ratio | sum(rate(errors[5m])) / sum(rate(requests[5m])) with identical label sets |
| Alert when a target or series disappears | up == 0 per target; absent(up{job="api"}) fires only when every series is gone |

## Commands and code

```promql
sum by (route) (rate(http_requests_total{status=~"5.."}[5m]))
  / sum by (route) (rate(http_requests_total[5m]))
histogram_quantile(0.99, sum by (le) (rate(http_server_request_duration_seconds_bucket[5m])))
increase(jobs_failed_total[1h]) > 0
absent(up{job="payments"} == 1)
```

## Pitfalls

- irate uses the last two samples only; good for zoomed-in graphs, bad for alerts.
- Windows shorter than two scrapes return nothing, making alerts flap.
- Dividing series with different label sets returns empty results or many-to-one errors; use on()/ignoring() or aggregate first.
- increase() extrapolates and can show fractional values for integer counters; that is expected.
