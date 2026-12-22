# Instrument distributed tracing with OpenTelemetry: background

## Notes
Trace-to-log correlation (`trace_id` in JSON logs) delivers more day-one debugging value than instrumenting 50 custom micro-spans.

## Result format
OTel instrumentation checklist: SDK/propagator setup, manual span conventions, async queue inject/extract pattern, log correlation fields and OTel Collector pipeline config.

## Failure cases
- Traces break behind an API gateway or reverse proxy: verify the proxy forwards `traceparent`/`tracestate` headers intact and does not strip unknown headers.
- Batch worker processes 100 messages at once: create one consumer span with OpenTelemetry **Span Links** pointing to each message's producer context instead of picking an arbitrary single parent.

## Sources (checked 2026-12-20)
- OpenTelemetry Documentation, Instrumentation & Semantic Conventions (opentelemetry.io/docs/concepts/semantic-conventions)
- W3C Trace Context Specification (w3.org/TR/trace-context)
- Primary guidance reference: https://opentelemetry.io/docs/specs/semconv/registry/attributes/messaging/
