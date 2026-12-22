---
name: run-openapi-contract-testing
description: "use this when validating that a running HTTP API implementation matches its OpenAPI 3.0/3.1 specification automatically in CI: running schema-driven property/conformance tests (Schemathesis, Prism, OpenAPI validator middleware), checking status codes, response payloads, content types and auth boundaries, and catching undocumented drift before merge. Not for authoring OpenAPI specs from scratch."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "testing, openapi, contract-testing, api, ci, schemas"
  example-task: "Set up a CI job using Schemathesis to verify all GET/POST endpoints of a FastAPI service against openapi.yaml without hitting production data."
---
# Run OpenAPI contract testing

## When to use / not
- Use for verifying that an HTTP service's runtime behavior conforms strictly to its OpenAPI specification.
- Not for authoring OpenAPI schemas from scratch (see design-openapi-descriptions) or consumer-driven Pact contracts between internal microservices (see write-contract-tests-between-services).

## Steps
1. **Pin a single source of truth for the spec**: generate or lint `openapi.yaml` first (e.g. Spectral / Redocly) so broken `$ref`s or ambiguous schemas fail before runtime tests execute.
2. **Spin up an isolated test instance**: run the service against a seeded ephemeral test database with external webhooks/third-party APIs stubbed and deterministic auth tokens.
3. **Run automated conformance checks (pinned version)**: pin a specific Schemathesis release (e.g. v4.x) and run `schemathesis run openapi.yaml --url http://127.0.0.1:8000 --checks all` (or validator middleware) against a fixed declared OpenAPI version (e.g. OpenAPI 3.1.0 or 3.0.3).
4. **Control stateful endpoints safely**: provide explicit auth headers, link/stateful chains (`links` in OpenAPI or custom hooks) for `POST -> GET -> DELETE` flows, and exclude destructive admin endpoints only with documented justification.
5. **Test negative cases too**: verify malformed payloads, missing required fields and wrong content types return documented `400`/`415`/`422` error schemas rather than `500` stack traces.
6. **Gate pull requests on schema regressions**: fail CI when an endpoint returns undocumented fields (if `additionalProperties: false`), undocumented status codes or unexpected `5xx` responses.
7. **Store redacted minimal reproducers**: log the failing `curl` command (with `Authorization`/cookie/API-key headers redacted!) and random seed (`--seed` in Schemathesis v4; `--hypothesis-seed` in older v3) so developers reproduce drift locally without leaking credentials.

## Pitfalls
- Running schema-driven tests against a shared staging environment without auth scoping, creating thousands of junk records.
- Writing overly loose schemas (`type: object` with no properties) that make contract tests pass vacuously.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
