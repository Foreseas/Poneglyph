# Configure OpenTelemetry trace context propagation across HTTP and queues: background

## Notes
W3C `traceparent` propagation across both HTTP and queue message headers turns blind cross-service debugging into a single unified waterfall view.

## Result format
Unified end-to-end OpenTelemetry traces linked across HTTP and async queue hops, correlated with structured logs.

## Failure cases
- Incoming `traceparent` from external untrusted browsers/clients lets attackers force 100% trace sampling: use `ParentBased` sampling at internal hops, and strip/ignore untrusted external `traceparent` at the public edge gateway (or link it instead of trusting its sampled flag).
- Span appears in Jaeger/Tempo with a broken parent: check whether a reverse proxy or message broker stripped lowercase/custom headers.

## Sources (checked 2026-12-23)
- W3C Recommendation: Trace Context (`traceparent` / `tracestate`) (https://www.w3.org/TR/trace-context/)
- OpenTelemetry Specification: Trace Data Model & Context Propagation (https://opentelemetry.io/docs/specs/otel/trace/data-model/)
