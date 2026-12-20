---
name: design-json-schemas
description: "use this when defining or reviewing a JSON Schema for validating JSON data in APIs, configuration files or data pipelines: choosing the schema dialect, types, required properties, formats, enums, arrays, combining schemas, references and definitions, additional properties, and testing with valid and invalid examples. Not for OpenAPI design overall or database schemas."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "data, json-schema, validation, api, configuration, data-contracts"
  example-task: "Write a JSON Schema for an order object with items, customer and status."
---
# Design JSON Schemas

## Steps
1. **Choose dialect**: declare `"$schema"`, e.g. `https://json-schema.org/draft/2020-12/schema`.
2. **Types**: `object`, `array`, `string`, `number`, `integer`, `boolean`, `null`.
3. **Properties** and `required` list; `additionalProperties: false` to reject unknown keys when strict.
4. **Constraints**: `minLength`, `pattern`, `minimum`, `enum`, `format` (date-time, email, uuid; annotation vs assertion depends on dialect/config).
5. **Arrays**: `items`, `minItems`, `uniqueItems`.
6. **Reuse**: `$defs` and `$ref`.
7. **Combining**: `allOf`, `anyOf`, `oneOf`, `not`; conditionals `if/then/else`.
8. **Descriptions** and examples for documentation.
9. **Test**: validate valid and invalid samples with a validator library; check error messages.
10. **Version** schemas and document changes.

## Example
```json
{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object",
 "properties":{"id":{"type":"string"},"status":{"enum":["new","paid","shipped"]}},
 "required":["id","status"],"additionalProperties":false}
```

## Pitfalls
- Different validators support different drafts.
- `format` not enforced by default in some validators.
- Overly strict schemas breaking forward compatibility.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
