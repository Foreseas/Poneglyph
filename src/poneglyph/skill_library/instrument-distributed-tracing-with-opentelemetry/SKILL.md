---
name: instrument-distributed-tracing-with-opentelemetry
description: "use this when adding end-to-end OpenTelemetry distributed tracing across microservices, HTTP APIs, queues and databases: propagating W3C traceparent context across sync and async boundaries, applying OpenTelemetry semantic conventions, adding low-cardinality span attributes, linking structured logs with trace_id/span_id and configuring an OTLP Collector pipeline. Not for trace sampling cost math alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "observability, opentelemetry, tracing, distributed-systems, telemetry, debugging"
  example-task: "Instrument a Python FastAPI gateway and Go worker communicating over HTTP and RabbitMQ with OpenTelemetry W3C context propagation and log correlation."
---
# Instrument distributed tracing with OpenTelemetry

## When to use / not
- Use for setting up OpenTelemetry tracing instrumentation, context propagation and log correlation across services.
- Not for optimizing sampling ratios and storage spend after tracing is already deployed (see sample-traces-cost-effectively) or reducing Prometheus metric cardinality (see control-telemetry-cardinality).

## Steps
1. **Standardize on W3C Trace Context (`traceparent` / `tracestate`)**: configure OpenTelemetry SDK propagators uniformly across gateways, HTTP clients and message brokers so traces never fracture into orphan islands.
2. **Start with auto-instrumentation, then add targeted manual spans**: let official OTel instrumentation libraries capture HTTP, gRPC, SQL and Redis edges automatically; add manual spans only for key business stages (checkout, PDF render, external provider call) rather than wrapping every tiny helper function.
3. **Follow OTel Semantic Conventions for span names and attributes**: use low-cardinality span names (`GET /orders/{id}`, NEVER `GET /orders/984123`!) and standard attributes (`http.request.method`, `db.system.name`, `messaging.operation.type`, `service.name`, `deployment.environment.name`).
4. **Propagate context explicitly across async queues and threads**: inject `traceparent` into message headers/metadata on publish and extract it as parent (or span **Link** for batch fan-in consumers) in the worker.
5. **Correlate logs with traces**: inject `trace_id` and `span_id` into every structured JSON log line automatically so engineers jump from an error log straight to the full waterfall trace.
6. **Record errors cleanly on spans**: call `span.record_exception(err)` and set span status to `ERROR` only on genuine failures (e.g. `5xx` server errors, unhandled exceptions — not expected `404`s), scrubbing PII/secrets from SQL params and headers.
7. **Export via OTLP to an OpenTelemetry Collector**: keep app SDKs vendor-neutral using OTLP/gRPC or OTLP/HTTP to a local/gateway OTel Collector that handles batching, redaction, sampling and backend routing.

## Pitfalls
- Putting raw URLs with user IDs or UUIDs into span names, exploding UI grouping and backend cardinality.
- Forgetting to inject/extract trace headers across async queues or background goroutines/threads, breaking end-to-end traces at the most interesting boundary.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
