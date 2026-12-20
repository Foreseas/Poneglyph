---
name: use-http-status-codes-consistently
description: "use this when designing or reviewing HTTP/REST API responses so clients, caches and monitoring handle success and errors predictably: choosing the right 2xx, 3xx, 4xx and 5xx codes, distinguishing 401 vs 403 and 400 vs 409 vs 422, pairing 429/503 with Retry-After, and returning structured RFC 9457 Problem Details error bodies. Not for GraphQL or gRPC status mapping."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "api, http, status-codes, rest, rfc9457, backend"
  example-task: "Pick consistent HTTP status codes and error payloads for a REST API's create, validation and rate-limit endpoints."
---

# Use HTTP status codes consistently

## Core status code map
- **2xx Success**: `200 OK` (sync read/update with body), `201 Created` (+ `Location` header for newly created resource), `202 Accepted` (async job queued), `204 No Content` (DELETE/update with empty body).
- **3xx Redirect/Cache**: `301`/`308` permanent (308 preserves method), `302`/`307` temporary (307 preserves method), `304 Not Modified` (conditional GET with `ETag`/`If-None-Match`).
- **4xx Client errors** (client must change request; do not blindly retry):
  - `400 Bad Request`: malformed syntax / unparseable JSON;
  - `401 Unauthorized`: missing or invalid authentication (include `WWW-Authenticate`);
  - `403 Forbidden`: authenticated, but lacks permission (do not use 401 here);
  - `404 Not Found`: resource does not exist (also used intentionally to avoid leaking existence of private resources);
  - `409 Conflict`: resource state conflict (e.g. duplicate unique key or conflicting state transition);
  - `412 Precondition Failed`: failed conditional header precondition (e.g. stale `ETag` sent in `If-Match`);
  - `422 Unprocessable Content`: syntactically valid payload failing domain/validation rules;
  - `429 Too Many Requests`: rate limit hit — optionally include `Retry-After` when a reset window is known.
- **5xx Server errors** (server fault; safe to retry idempotent calls with backoff): `500` unexpected bug, `502` bad upstream, `503` temporarily overloaded/maintenance (+ `Retry-After`), `504` upstream timeout.

## Error body standard (RFC 9457 Problem Details)
Return `Content-Type: application/problem+json` with `type`, `title`, `status`, `detail` and optional `errors[]` field list — never leak stack traces in production.

## Pitfalls
- Returning `200 OK` with `{"ok": false, "error": "..."}` (breaks HTTP caches, metrics, alerts and SDKs).
- Returning `500` for invalid user input.

## Output
Endpoint-by-endpoint status code table and an RFC 9457 error JSON schema.

## Common failure cases
- Legacy clients expect custom error JSON: version the API or keep `application/problem+json` additive fields.

See `references/background.md` for background notes, example prompt, and sources.
