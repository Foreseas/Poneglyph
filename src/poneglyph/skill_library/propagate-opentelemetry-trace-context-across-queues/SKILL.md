---
name: propagate-opentelemetry-trace-context-across-queues
description: "use this when distributed traces split into disconnected orphan spans across microservices, HTTP clients, or async message queues (SQS/Kafka/RabbitMQ) and you need clean W3C `traceparent` injection/extraction, async span links, and consistent sampling. Not for full Collector cluster sizing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "observability, opentelemetry, tracing, distributed-systems, queues, debugging"
  example-task: "Propagate W3C `traceparent` and `tracestate` headers across an HTTP API -> RabbitMQ job publisher -> background worker so one end-to-end trace connects the whole request."
---
# Configure OpenTelemetry trace context propagation across HTTP and queues

## When to use / not
- Use whenever instrumenting multi-service HTTP calls or asynchronous queue producers/consumers with OpenTelemetry.
- Not for single-process monolith profiling where structured logs or local profilers suffice.

## Steps
1. **Standardize on W3C Trace Context (`traceparent` + `tracestate`) everywhere:** configure the global OpenTelemetry `TextMapPropagator` to W3C Trace Context (plus `W3CBaggagePropagator` only if needed) across every language/service — mismatched proprietary propagators (B3 vs. W3C vs. Jaeger) silently break traces at service hops.
2. **Inject context explicitly at async queue/job boundaries:** HTTP auto-instrumentation injects `traceparent` into outbound HTTP headers automatically, but **message queues usually require manual injection** into message attributes/headers on publish (`propagator.inject(carrier)`) and extraction on consume (`ctx = propagator.extract(carrier)`).
3. **Use Span Links (not just parent-child) for batch consumers:** when a worker pulls a batch of messages from multiple requests, create a new batch-consumer span (which may start a **new `trace_id`**) with **Span Links** pointing to every message's extracted `SpanContext` rather than picking one arbitrary parent.
4. **Propagate `trace_id` and `span_id` into structured JSON logs:** attach the active span's `trace_id` and `span_id` to every log record so engineers can jump in one click between traces and logs.
5. **Verify three scenarios in automated tests:** (a) **trusted single-message flow** (HTTP -> queue -> worker shares `trace_id` and `parent_span_id` continuity), (b) **batch consumer** (asserts Span Links to all input contexts, allowing a new consumer `trace_id`), and (c) **untrusted external edge `traceparent`** (stripped or linked without trusting its `sampled` flag).

## Pitfalls
- Spawning background threads/goroutines/tasks without explicitly copying the active OpenTelemetry `Context` — child work loses its parent trace and spawns disconnected root spans.
- Passing sensitive user PII inside OpenTelemetry `Baggage` headers — baggage propagates across every downstream service and third-party HTTP call automatically.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
