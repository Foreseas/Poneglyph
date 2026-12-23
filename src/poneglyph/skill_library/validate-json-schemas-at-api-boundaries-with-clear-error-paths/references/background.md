# Validate JSON schemas at API boundaries with clear error paths: background

## Notes
Strict, bounded boundary validation with exact JSON Pointer error paths eliminates whole classes of mass-assignment bugs, 500 crashes, and integration support tickets.

## Result format
Compiled boundary schema validation returning RFC 9457 Problem Details with exact field pointers and safe payload bounds.

## Failure cases
- JavaScript/JSON loses precision on integers outside `±(2^53 - 1)`: represent 64-bit snowflakes/monetary decimals as validated strings (or explicitly bounded integer minor units like cents within safe integer limits).
- Validation rejects valid optional fields sent as `null`: in JSON Schema 2020-12 model nullable fields explicitly via a **type union** (e.g., `"type": ["string", "null"]`) rather than OpenAPI 3.0's `nullable: true`.

## Sources (checked 2026-12-23)
- IETF RFC 9457: Problem Details for HTTP APIs (https://www.rfc-editor.org/rfc/rfc9457.pdf#page=8)
- JSON Schema Specification (Draft 2020-12) (https://json-schema.org/specification)
