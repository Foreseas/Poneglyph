---
name: choose-metric-types-and-histogram-buckets
description: "Use this when instrumenting code with Prometheus or OpenTelemetry metrics and choosing counters, gauges, histograms or summaries. Covers histogram buckets for latency SLOs, why summaries cannot be aggregated, native/exponential histograms, units and naming, and avoiding resets and double counting."
metadata:
  version: "1.0.1"
  tags: "metrics, prometheus, histogram, counter, gauge, summary, opentelemetry-metrics"
  example-task: "We track request latency with a summary per pod and cannot get a fleet-wide p99. Re-instrument with proper metric types."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Choose metric types and histogram buckets

## Decision table

| Situation | Do |
| --- | --- |
| Things that only go up (requests, errors, bytes) | counter, query with rate() |
| Current values (queue depth, memory, in-flight) | gauge |
| Latency or sizes with fleet-wide percentiles | histogram with buckets around SLO thresholds, or native/exponential histograms |
| Per-instance precise quantiles only | summary (its quantiles cannot be aggregated across instances; _sum and _count can) |

## Commands and code

```python
from prometheus_client import Histogram, Counter
REQ = Histogram('http_server_request_duration_seconds', 'Request latency',
    ['method', 'route', 'status'], buckets=(.025, .05, .1, .25, .3, .5, 1, 2.5, 5))
ERR = Counter('jobs_failed_total', 'Failed jobs', ['job'])
# PromQL p99: histogram_quantile(0.99, sum by (le, route) (rate(http_server_request_duration_seconds_bucket[5m])))
```

## Pitfalls

- Averaging per-instance quantiles is mathematically wrong; aggregate buckets, then compute quantiles.
- Put a bucket boundary exactly at your SLO threshold (e.g. 0.3s) to count good events precisely.
- Use base units (seconds, bytes) and _total suffix for counters.
- High-cardinality labels (user id, raw path) multiply series; use route templates.
