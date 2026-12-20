---
name: document-rest-apis
description: "use this when writing or improving documentation for a REST API: overview and authentication, endpoint reference with methods, parameters, request and response examples, error codes, pagination, rate limits, versioning and changelog, quickstart, and keeping docs in sync with the API using OpenAPI. Not for designing the API contract itself."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "documentation, rest-api, api-docs, openapi, developer-experience, reference"
  example-task: "Write documentation for a small REST API that manages tasks."
---
# Document REST APIs

## Sections
1. **Overview**: what the API does, base URL, versions.
2. **Quickstart**: first successful request in minutes with curl.
3. **Authentication**: method, how to get credentials, examples; never real keys.
4. **Endpoints**: for each: method + path, description, path/query/header parameters (type, required, default), request body schema and example, responses with status codes and examples.
5. **Errors**: error format, list of codes and meanings, how to fix.
6. **Pagination, filtering, sorting**.
7. **Rate limits** and retry guidance.
8. **Versioning and changelog**.
9. **SDKs and support**.

## Keep in sync
- Generate reference from OpenAPI spec where possible (see design-openapi-descriptions); review generated text.
- Test every example by running it.
- CI check for spec changes without doc updates.

## Style
- Consistent terms, present tense, code samples in several languages if audience needs.
- Realistic example values, no secrets.

## Pitfalls
- Outdated examples.
- Missing error documentation.
- No quickstart.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
