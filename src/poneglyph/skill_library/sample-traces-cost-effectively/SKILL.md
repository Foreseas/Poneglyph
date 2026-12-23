---
name: sample-traces-cost-effectively
description: "Use this when tracing volume and cost are too high, or important traces (errors, slow requests) are missing because of sampling. Covers head-based vs tail-based sampling, parent-based samplers, the OpenTelemetry Collector tail_sampling processor, keeping errors and slow traces, and adjusting metrics for sampling."
metadata:
  version: "1.0.1"
  tags: "trace-sampling, tail-sampling, opentelemetry-collector, head-sampling, observability-cost, tracing, parentbased"
  example-task: "We sample 1% of traces at the SDK and never have traces for the errors we investigate. Redesign sampling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Sample traces cost effectively

## Decision table

| Situation | Do |
| --- | --- |
| Low volume | sample 100% |
| Need all errors and slow requests | tail sampling in the Collector (policies: status_code ERROR, latency > threshold, plus probabilistic baseline) |
| Head sampling only | parent-based ratio sampling (ProbabilitySampler where available; TraceIdRatioBased is deprecated) so whole traces are kept or dropped |
| Metrics from traces | generate span metrics before sampling (spanmetrics connector) |

## Commands and code

```yaml
processors:
  tail_sampling:
    decision_wait: 10s
    policies:
      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
      - { name: slow, type: latency, latency: { threshold_ms: 1000 } }
      - { name: base, type: probabilistic, probabilistic: { sampling_percentage: 5 } }
```

## Pitfalls

- Tail sampling needs all spans of a trace on the same collector instance; use the loadbalancing exporter by trace id.
- Independent head sampling per service breaks traces; use parent-based samplers.
- Counting requests from sampled traces underestimates; derive rates from metrics.
- decision_wait too short drops late spans; too long increases memory.
