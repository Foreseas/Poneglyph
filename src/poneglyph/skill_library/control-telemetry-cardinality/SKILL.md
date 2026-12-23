---
name: control-telemetry-cardinality
description: "Use this when adding or reviewing metrics, labels, log fields or trace attributes, or when Prometheus or a metrics bill explodes after a release, dashboards need per-customer latency, or percentiles must be combined across instances. Covers series count as the product of label values, which values never belong in metric labels, route templates, histograms vs summaries and aggregating quantiles, bucket choice, where high-cardinality data belongs (logs, traces, exemplars), log stream labels, and how to find the offending series."
metadata:
  version: "0.1.0"
  tags: "metrics, cardinality, prometheus, labels, high-cardinality, time-series, histogram, summary, histogram-quantile, percentiles, buckets, opentelemetry, exemplars, structured-logging, loki-labels, observability-cost, series-churn"
  requires: "code-reading"
  example-task: "After a release Prometheus memory exploded; the new code added http_requests_total with path and user_id labels and a summary with quantiles per path, and on-call wants per-customer p99 across 40 pods."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  sources: "Prometheus docs (naming and labels, histograms and summaries, instrumentation practices), OpenTelemetry semantic conventions for HTTP (http.route), Grafana Loki label best practices"
  not-checked: "native histogram maturity per Prometheus version; vendor billing models"
---

# Control telemetry cardinality

Inputs: the new or changed instruments with their labels, expected distinct
values per label, scrape or export interval, and the questions on-call must
answer. Output: bounded labels, the right instrument type, and a home for
every high-cardinality field.

## Series math

Series per metric = product of distinct values of every label, times
classic histogram buckets (+2 for `_sum` and `_count`), times instances; the
product is an upper bound. 30 routes x 5 status classes x (12 buckets incl.
`+Inf` + 2) x 40 pods = 84,000 series; adding `user_id` with 50,000 users
multiplies that by 50,000.

## Where a field belongs

| Field | Metric label | Log / trace attribute |
| --- | --- | --- |
| Route template (`/orders/{id}`), method, status class, region | yes | yes |
| Raw path, query string, user or tenant id, email, request id, error message | no | only allow-listed and redacted fields (logs, spans, exemplars); never emails or tokens |
| Tenant tier or a fixed list of top customers | yes, if bounded and small | yes |

## Rules

- Label values must come from a bounded, known set. Map raw paths to the router's template; collapse unknown routes to one value; map errors to a code, not a message.
- Per-customer latency belongs in traces or logs (query by tenant there) or in a separate low-resolution pipeline, not in the main metrics.
- Summary quantiles cannot be aggregated: averaging p99 across 40 pods is meaningless. Use histograms and aggregate buckets first: `histogram_quantile(0.99, sum by (le, route) (rate(http_request_duration_seconds_bucket[5m])))`.
- Classic histograms: buckets must bracket the SLO threshold (one bucket boundary exactly at it) and the expected range; every extra bucket multiplies series. Native histograms use a different cost model (resolution setting, one composite series).
- Initialize labelled counters to 0 for known values, otherwise `rate()` and alerts see no series until the first event.
- Pod or container labels that change every deploy create series churn; keep them off application metrics unless needed.
- Span names are low-cardinality (`GET /orders/{id}`), attributes can be high-cardinality. Use OpenTelemetry views or relabelling to drop attributes before export, then check that dropping a label does not create duplicate series; attributes dropped by a view can still appear on exemplars, so sanitize sensitive attributes before recording.
- Log stream labels in Loki-style systems must be low-cardinality (app, env, level); put ids in the log line or structured metadata.
- Never log or label secrets, tokens or full personal data; redact at the source.

## Find the offender

```promql
# heavy: scans every series; start with GET /api/v1/status/tsdb and narrow the selector first
topk(10, count by (__name__) ({__name__=~".+"}))
count by (path) (http_requests_total)
```

- The Prometheus TSDB status page lists the labels with most values; vendors offer a cardinality explorer.
- Add a CI or review check: new labels must state their maximum distinct values.

## Pitfalls

- Fixing an explosion by raising memory instead of dropping the label.
- Recording rules that keep the high-cardinality label.
- Exemplars or trace links treated as a replacement for logs; they sample.
