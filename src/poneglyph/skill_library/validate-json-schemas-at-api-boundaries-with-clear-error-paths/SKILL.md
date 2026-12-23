---
name: validate-json-schemas-at-api-boundaries-with-clear-error-paths
description: "use this when accepting JSON request payloads in HTTP APIs or config loaders and needing strict boundary validation (rejecting unknown fields, enforcing length/number bounds, returning RFC 9457 Problem Details with exact JSON Pointer field paths) so malformed inputs fail cleanly with `400`/`422` instead of `500` crashes. Not for HTML form UX."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "api, json-schema, validation, backend, error-handling, security"
  example-task: "Add strict JSON Schema / Pydantic / Zod boundary validation to a `POST /orders` endpoint that rejects extra properties, caps array lengths, and returns structured field-level error pointers."
---
# Validate JSON schemas at API boundaries with clear error paths

## When to use / not
- Use at every external API ingress, webhook handler, or configuration file loader before passing data into business logic.
- Not for internal strongly-typed function calls inside the same trusted process boundary.

## Steps
1. **Validate at the outermost boundary BEFORE touching DB or business logic:** parse JSON once with a max request body size limit (e.g. 1 MB), then validate against an explicit schema (JSON Schema Draft 2020-12, Zod, Pydantic v2, or OpenAPI schema).
2. **Be explicit about unknown fields (`additionalProperties: false` for strict inputs):** reject typos like `emial` instead of silently ignoring them on write endpoints (for forward-compatible webhooks/read payloads where providers add new fields, allow unknown fields intentionally and document why).
3. **Bound EVERY string, number, and array (and enable format assertions explicitly):** specify `maxLength`, `minimum`/`maximum` (including safe integer bounds for minor-unit amounts), `maxItems`, and strict enums—note that in JSON Schema 2020-12 `format` is **annotation-only by default**, so enable format assertion explicitly in your validator.
4. **Return consistent RFC 9457 Problem Details:** respond with HTTP `400` or `422` (`application/problem+json`) containing `type`, `title`, and a **problem-type-defined extension member** such as `errors` carrying RFC 6901 JSON Pointers (properly escaping `~` as `~0` and `/` as `~1`, e.g., `/items/2/quantity`) and clear reasons—NEVER leak stack traces or SQL errors.
5. **Compile schemas once at startup, not per request:** pre-compile JSON Schema validators (Ajv, jsonschema, Pydantic TypeAdapter) at boot to keep per-request validation overhead low and predictable.

## Pitfalls
- Validating only inside the frontend browser and trusting raw `req.body` on the server — trivially bypassed with `curl`.
- Returning only a generic `400 Bad Request: invalid input` with no field path, forcing API consumers to guess which of 25 fields failed.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
