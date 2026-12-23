---
name: validate-request-payloads-strictly
description: "Use this when an API accepts JSON, form or query input and needs boundary validation in TypeScript (zod), Python (pydantic), C# or Go. Covers rejecting unknown fields, coercion surprises, size and depth limits, enum and format checks, and returning field-level errors without leaking internals."
metadata:
  version: "1.0.1"
  tags: "input-validation, zod, pydantic, schema-validation, json, api, coercion"
  example-task: "Our FastAPI endpoints accept extra fields and silently coerce '1' to True; a client set is_admin via an unknown field passed to the ORM. Make validation strict."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Validate request payloads strictly

## Decision table

| Situation | Do |
| --- | --- |
| Unknown fields | reject (zod .strict(), pydantic extra='forbid', System.Text.Json UnmappedMemberHandling.Disallow in .NET 8) |
| Types | strict mode where coercion is dangerous (pydantic strict=True per field, zod without z.coerce) |
| Sizes | max body size at the server, max string length and array length in the schema, max nesting depth |
| Errors | 400/422 with field paths and messages; never echo stack traces |

## Commands and code

```python
from pydantic import BaseModel, ConfigDict, Field
class CreateUser(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    email: str = Field(max_length=254)
    tags: list[str] = Field(default_factory=list, max_length=20)
# Go: dec := json.NewDecoder(io.LimitReader(r.Body, 1<<20)); dec.DisallowUnknownFields()
```

## Pitfalls

- Passing the validated object straight into ORM constructors reintroduces mass assignment for fields added to the model later.
- Pydantic lax mode turns 'yes', 1 and 'true' into True; strictness is opt-in.
- Go's json.Decoder ignores trailing data after the first value unless you decode a second time and require io.EOF.
- Validation in the frontend only is not validation.
