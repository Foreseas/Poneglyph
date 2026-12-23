---
name: write-useful-structured-logs
description: "Use this when designing application logging for production debugging: JSON structured logs, consistent field names, correlation ids, log levels, volume control, and making logs queryable. Covers OpenTelemetry semantic conventions, request/trace ids in every line, exception logging, and sampling noisy logs."
metadata:
  version: "1.0.0"
  tags: "structured-logging, json-logs, correlation-id, log-levels, observability, logging, opentelemetry"
  example-task: "Our logs are free-text lines from 12 services; finding all logs for one failing request takes an hour. Redesign logging."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write useful structured logs

## Decision table

| Situation | Do |
| --- | --- |
| Format | one JSON object per line with timestamp (UTC ISO 8601), level, message, service, trace_id, span_id |
| Context | bind request id, user id (or hash), tenant once per request via context/MDC |
| Errors | log once at the boundary with stack trace and context; do not log-and-rethrow at every layer |
| Volume | DEBUG off in production, sample repetitive INFO, rate-limit identical errors |

## Commands and code

```python
import structlog
structlog.configure(processors=[structlog.contextvars.merge_contextvars,
    structlog.processors.add_log_level, structlog.processors.TimeStamper(fmt='iso', utc=True),
    structlog.processors.dict_tracebacks, structlog.processors.JSONRenderer()])
structlog.contextvars.bind_contextvars(request_id=rid, trace_id=tid)
log.info('order.created', order_id=o.id, amount_minor=o.amount)
```

## Pitfalls

- Messages with interpolated values cannot be grouped; keep the message constant and values in fields.
- Field name drift (userId, user_id, uid) breaks queries; agree on a schema.
- Logging inside tight loops can dominate CPU and cost; aggregate or sample.
- Logs are not metrics: count events with metrics, not by counting log lines.
