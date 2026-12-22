# Run OpenAPI contract testing: background

## Notes
Runtime OpenAPI contract testing closes the gap between stale API docs and real server behavior by treating the spec as an executable test suite.

## Result format
CI workflow snippet, Schemathesis/validator configuration, auth/hook setup for stateful endpoints and failure-triage checklist.

## Failure cases
- Generated fuzz payloads trigger `401` on every endpoint: supply a valid test bearer token via `-H 'Authorization: Bearer ...'` and test unauthenticated `401` paths as a separate targeted check.
- Nullable fields fail strict OpenAPI 3.0 vs 3.1 validation: align spec syntax (`nullable: true` in 3.0 vs `type: ['string', 'null']` in 3.1) with the validator's supported version.

## Sources (checked 2026-12-20)
- OpenAPI Initiative, OpenAPI Specification 3.1.0 (spec.openapis.org/oas/latest.html)
- Schemathesis Documentation, API Testing with OpenAPI (schemathesis.readthedocs.io)
