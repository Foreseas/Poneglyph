---
name: design-openapi-descriptions
description: "use this when writing an OpenAPI 3 contract for documentation and SDK generation. Model path parameters, required versus nullable values, reusable error schemas, bearer security and operation IDs, then test generated clients."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "openapi, api-design, json-schema, code-generation, http-errors"
  example-task: "Describe the order lookup endpoint and generate a typed client that handles missing orders and authentication errors correctly."
---

# Design OpenAPI descriptions that generate usable clients

## When to use

Start from observed HTTP exchanges, supported clients and compatibility policy. Use an event contract for asynchronous message delivery. An OpenAPI file describes security requirements but cannot enforce them.

## Prerequisites

Pin a validator and client generator with tested support for the chosen dialect. Examples use OpenAPI 3.1.1, JSON Schema 2020-12 semantics and OpenAPI Generator CLI. Use only reviewed local references and templates.

## Decision table

| Situation | Action |
| --- | --- |
| 3.1 consumer | Model null as a type, for example `type: [string, "null"]`. Quote the YAML null type. |
| 3.0 consumer | Use `type: string` with `nullable: true` in the same schema. Check for other unsupported 3.1 constructs before conversion. |
| Optional versus nullable | The containing object's `required` list controls presence. A required nullable field must still be sent. |
| Alternative or joint authentication | Separate security list entries mean OR. Multiple schemes within one entry mean AND. Operation-level `security: []` removes inherited requirements. |

## Steps / commands

1. Assign stable unique operation IDs. Match every template name with a required path parameter. Save this complete example as `api.yaml`.

```yaml
openapi: 3.1.1
info: {title: Orders, version: "1.0.0"}
security: [{bearer: []}]
paths:
  /orders/{id}:
    get:
      operationId: getOrder
      parameters: [{name: id, in: path, required: true, schema: {type: string, format: uuid}}]
      responses:
        "200":
          description: Order found
          content: {application/json: {schema: {$ref: "#/components/schemas/Order"}}}
        "401":
          description: Authentication required
          headers: {WWW-Authenticate: {schema: {type: string}, example: Bearer}}
        "404":
          description: Unknown order
          content: {application/problem+json: {schema: {$ref: "#/components/schemas/Problem"}}}
components:
  securitySchemes: {bearer: {type: http, scheme: bearer}}
  schemas:
    Order:
      type: object
      required: [id, note]
      properties: {id: {type: string, format: uuid}, note: {type: [string, "null"]}}
    Problem:
      type: object
      required: [title, status]
      properties: {title: {type: string}, status: {type: integer, minimum: 400, maximum: 599}}
```

2. For writes, put media types under `requestBody.content` and set `requestBody.required: true` when the body is mandatory. Separate input from output schemas for server-generated fields. Specify array parameter `style` and `explode` to match real URLs.
3. Run `openapi-generator-cli validate -i api.yaml`. Generate into a new empty directory with `openapi-generator-cli generate -i api.yaml -g typescript-fetch -o generated`. Compile in the consumer's toolchain and exercise the real serializer against a mock server.

## Pitfalls

- Quote status keys and local references in YAML. Unquoted `#` starts a comment. Declaring a scheme under components does not activate it.
- The OpenAPI dialect and `info.version` are independent. Generator support for null unions and format checks varies. Validate UUIDs in the server too.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
