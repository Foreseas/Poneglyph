---
name: configure-opentelemetry-tail-sampling-for-error-traces
description: "use this when distributed tracing costs are exploding under high traffic and you want the OpenTelemetry Collector `tailsampling` processor to keep 100 % of error and high-latency traces while sampling only 1–5 % of healthy fast traces. Not for single-span head sampling at the SDK."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "observability, opentelemetry, tracing, devops, telemetry"
  example-task: "Deploy a two-tier OpenTelemetry Collector topology with `loadbalancingexporter` routing by `traceID` into a `tailsampling` pool keeping all 5xx and >1 s traces."
---
# Configure OpenTelemetry tail sampling for error traces

## When to use / not
- Use when you need full visibility into rare errors and p99 latency outliers without paying to store 100 % of normal 200 OK traces.
- Never run `tailsampling` across multiple uncoordinated Collector replicas behind a round-robin load balancer—spans from the same trace land on different Collectors and sampling decisions split incoherently.

## Steps
1. **Deploy a two-tier Collector topology with trace-ID routing:** put a stateless gateway tier running `loadbalancing` exporter (`routing_key: traceID`) in front of your stateful tail-sampling Collector tier so **every span of a given trace lands on the exact same tail-sampling instance**.
2. **Size memory and `decision_wait` deliberately:** set `decision_wait` (e.g., `10s`–`30s`) longer than your typical end-to-end trace duration, set `num_traces` to match peak traces-per-second x `decision_wait`, and always place a `memory_limiter` processor BEFORE `tail_sampling` to prevent OOM kills.
3. **Define explicit `tail_sampling` policies (errors + slow traces + baseline probabilistic):** configure policies using `type: status_code` with `status_code: { status_codes: [ERROR] }`, `type: latency` (`latency: { threshold_ms: 1000 }`), and `type: probabilistic` (`probabilistic: { sampling_percentage: 2 }`) for healthy traffic.
4. **Filter out noisy health-check spans before sampling:** drop `/healthz`, `/readyz`, and `/metrics` spans upstream via `filter` processor so they never consume `tail_sampling` memory buffers.
5. **Monitor Collector internal metrics for dropped spans and early decisions:** watch `otelcol_processor_tail_sampling_count_traces_sampled`, `otelcol_processor_tail_sampling_sampling_trace_dropped_too_early`, and Collector RSS memory—if `dropped_too_early` climbs, raise `num_traces` or scale the sampling tier horizontally.

## Pitfalls
- Running multiple tail-sampling Collectors behind round-robin Kubernetes Services without trace-ID consistent hashing, producing broken half-traces.
- Setting `decision_wait` shorter than slow async jobs or forgetting `memory_limiter`, causing Collector OOM crashes during traffic spikes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
