# Configure OpenTelemetry tail sampling for error traces: background

## Notes
Tail sampling evaluates complete traces after spans arrive; any upstream head sampling or span filtering reduces what the tail sampler sees, so complete error capture cannot be guaranteed when upstream drops spans.

## Result format
A trace-ID-routed OpenTelemetry Collector `tail_sampling` pipeline configured to retain error/slow traces that reach the collector (within buffer/memory limits) plus a bounded percentage of healthy traces.

## Failure cases
- Traces show missing parent or child spans in the backend: confirm `loadbalancing` exporter uses `routing_key: traceID` and check if `decision_wait` expired before late async spans arrived.
- Collector pods OOMKill during incident bursts: add/tighten `memory_limiter` first, and only raise `num_traces` after verifying available RAM headroom or adding horizontally sharded tail-sampler replicas.

## Sources (checked 2026-12-23)
- OpenTelemetry Collector Contrib: Tail Sampling Processor README (https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/tailsamplingprocessor/README.md)
- OpenTelemetry Official Docs: Sampling Concepts & Tail Sampling Architecture (https://opentelemetry.io/docs/concepts/sampling/)
