---
name: validate-openapi-schemas-against-live-responses
description: "use this when keeping an OpenAPI 3.x specification honest by running automated contract tests that validate real HTTP status codes, headers, and JSON response bodies against the spec in CI. Not for writing OpenAPI documentation prose."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, openapi, api-testing, contract-testing, ci-cd"
  example-task: "Your frontend broke because a backend endpoint started returning `null` for a non-nullable field in `openapi.yaml`; add automated response validation to pytest/CI."
---
# Validate OpenAPI schemas against live API responses in CI

## When to use / not
- Use to prevent drift between an OpenAPI 3.0/3.1 contract and actual backend HTTP responses.
- Not for GraphQL schema validation or initial REST API design style guides.

## Steps
1. **Lint the OpenAPI spec itself first** (using Spectral or Redocly CLI) to verify valid OpenAPI 3.0/3.1 syntax, consistent `$ref`s, and explicit `required` / `nullable` (or `type: [string, 'null']` in 3.1) declarations.
2. **Test against an in-process or ephemeral test server** (e.g., FastAPI `TestClient`, Express `supertest`, or local Docker service with seeded fixtures)—never fuzz or run contract tests against production data.
3. **Validate every response in integration tests** using a **response-aware OpenAPI validator** matching your pinned OpenAPI dialect (3.0.x vs 3.1.x—e.g., `openapi-core` in Python, `jest-openapi` in Node, or `kin-openapi` in Go, not a raw JSON Schema validator alone) so status codes, `Content-Type`, headers, and schemas are asserted automatically.
4. **Add schema-based fuzzing against isolated fixtures** with **Schemathesis v4** (`st run openapi.yaml --url http://127.0.0.1:8000`) with external side effects mocked and real outbound network egress denied, catching undocumented 500s, missing edge-case status codes, and unexpected `null` fields.
5. **Check backwards compatibility** on PRs with `oasdiff breaking base.yaml head.yaml` so removing a field, tightening a type, or changing a required parameter fails CI unless explicitly versioned.
6. Pin the OpenAPI spec as a build artifact (or generate & diff it in CI) so code and spec can never drift silently.

## Pitfalls
- Using `additionalProperties: true` everywhere by default, which hides typos in newly added response field names.
- Only validating `200 OK` happy paths while ignoring `400`/`404`/`422` error payloads (which often drift from RFC 9457 / spec error schemas).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
