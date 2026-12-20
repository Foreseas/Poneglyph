# Design JSON Schemas: background

## Notes
JSON Schema is used by OpenAPI and many validators. Draft 2020-12 is the current major draft.

## Result format
The schema, sample valid/invalid documents, and validation results.

## Failure cases
- Validator errors unclear: check dialect and keywords.
- Evolving data: allow additional properties or version.
- Cross-file refs: ensure resolvers configured.

## Sources (checked 2026-12-18)
- JSON Schema specification and documentation (json-schema.org)
- Understanding JSON Schema (json-schema.org/understanding-json-schema)
