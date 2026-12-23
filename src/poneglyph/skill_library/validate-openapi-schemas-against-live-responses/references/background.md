# Validate OpenAPI schemas against live API responses in CI: background

## Notes
OpenAPI 3.1 aligns fully with JSON Schema Draft 2020-12 (`type: ['string', 'null']` replaces 3.0's `nullable: true`)—verify your validator supports the exact OpenAPI minor version you use.

## Result format
CI job running spec lint + live response contract validation + breaking-change diff with zero schema drift.

## Failure cases
- Schemathesis triggers rate limits or mutates shared test state: isolate each run against a fresh seeded local test database, **keep external side effects mocked**, and **deny real outbound network egress**.
- Legacy endpoint cannot be fixed immediately: document the real current shape accurately in the spec and open a versioned deprecation ticket rather than disabling validation globally.

## Sources (checked 2026-12-23)
- OpenAPI Initiative, OpenAPI Specification (https://spec.openapis.org/oas/latest.html)
- Schemathesis CLI Reference (https://schemathesis.readthedocs.io/en/stable/reference/cli/)
