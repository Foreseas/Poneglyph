---
name: configure-structured-json-logging-with-correlation-ids
description: "use this when instrumenting backend microservices or APIs so logs are machine-parseable JSON carrying a consistent request/trace correlation ID across async calls while scrubbing secrets and PII. Not for basic single-script Python logging setup."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, logging, observability, json, tracing, backend"
  example-task: "Debugging a multi-service checkout failure requires grepping 4 services' text logs; switch to structured JSON logs with propagated `request_id` / W3C `traceparent`."
---
# Configure structured JSON logging with request correlation IDs

## When to use / not
- Use for production web services, workers, and distributed backends ingested by centralized log systems.
- Not for interactive CLI user output (keep human-readable stdout for CLIs) or basic single-file Python logger configuration (see configure-python-logging-correctly).

## Steps
1. **Emit one JSON object per line (NDJSON)** to `stdout` with a fixed core schema: `timestamp` (UTC ISO-8601), `level`, `service`, `event` (short stable message), `request_id` / `trace_id`, and structured domain fields (`user_id`, `duration_ms`, `status_code`).
2. **Propagate correlation IDs automatically:** use a standard tracing propagator (e.g., OpenTelemetry W3C TraceContext propagator) for `traceparent`—or validate incoming `X-Request-ID` length/charset to prevent log injection and generate a UUIDv4 if absent—bind it to thread/async context (`contextvars`, `AsyncLocalStorage`, `context.Context`), and forward on outbound calls.
3. **Keep log messages static and put variables in structured keys:** in standard Python `logging` with a JSON formatter use `logger.info("order_failed", extra={"order_id": oid, "code": err})` (arbitrary keyword arguments like `order_id=oid` belong to `structlog` and raise `TypeError` in stdlib `logging`) so log queries and alerts aggregate cleanly.
4. **Redaction by default:** add a centralized log processor/filter that masks `Authorization`, `Cookie`, `Set-Cookie`, API keys, tokens, passwords, and sensitive PII fields *before* serialization.
5. **Control log volume and levels:** use `INFO` for high-signal lifecycle/request summaries (wide canonical log lines), `WARN` for recoverable anomalies, `ERROR` for actionable failures (with stack trace), and avoid `DEBUG` loops in production.
6. Test your logging pipeline in CI by asserting valid JSON output, present `request_id`, and redacted secret fixtures.

## Pitfalls
- Logging raw HTTP request headers or full request bodies—inevitably leaks Bearer tokens, session cookies, and customer passwords into log storage.
- Echoing untrusted `X-Request-ID` headers directly without sanitizing length/newlines.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
