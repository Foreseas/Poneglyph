# Configure structured JSON logging with request correlation IDs: background

## Notes
Aligning field names with OpenTelemetry semantic conventions (`trace_id`, `span_id`, `http.response.status_code`) makes correlating logs, metrics, and traces effortless.

## Result format
NDJSON log middleware with context-propagated correlation IDs, central secret redactor, and unit test verifying redaction.

## Failure cases
- Async background task loses `request_id`: explicitly copy the correlation context into the job payload when enqueuing and re-bind it in the worker.
- Log ingestion bill spikes: replace 15 per-request `INFO` lines with one rich canonical request-summary log line emitted at request completion.

## Sources (checked 2026-12-23)
- Python Official Documentation, `logging.Logger.debug` & `extra` parameter (https://docs.python.org/3/library/logging.html#logging.Logger.debug)
- W3C Trace Context Recommendation & OpenTelemetry Logging Specification (https://www.w3.org/TR/trace-context/ ; https://opentelemetry.io/docs/specs/otel/logs/)
