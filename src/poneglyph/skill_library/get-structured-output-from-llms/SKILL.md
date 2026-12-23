---
name: get-structured-output-from-llms
description: "Use this when an application needs JSON or typed objects from an LLM (extraction, classification, tool arguments). Covers native structured output / JSON schema modes, schema design for models, validating with Pydantic/Zod, repair and retry loops, enums for classification, and handling refusals and missing data."
metadata:
  version: "1.0.1"
  tags: "structured-output, json-schema, llm, pydantic, extraction, function-calling, validation"
  example-task: "We extract invoice fields with an LLM by asking for JSON in the prompt; 5% of responses fail to parse or invent fields. Make it reliable."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Get structured output from llms

## Decision table

| Situation | Do |
| --- | --- |
| Provider supports schema-constrained output | use it (strict JSON schema / response_format), not prompt-only JSON |
| Always | validate with Pydantic/Zod; on failure retry once with the validation error in the prompt |
| Unknown values | nullable fields and explicit 'not found' instead of forcing invention |
| Classification | enum field with a small fixed set plus 'other' |

## Commands and code

```python
class Invoice(BaseModel):
    model_config = ConfigDict(extra='forbid')
    number: str | None
    total_minor: int | None = Field(description='total in cents; null if absent')
    currency: Literal['EUR', 'USD', 'GBP'] | None
r = client.responses.parse(model=M, input=doc, text_format=Invoice)  # or provider equivalent
inv = r.output_parsed  # None on refusal or incomplete output: check before use
```

## Pitfalls

- Strict schema modes restrict JSON Schema features (e.g. all fields required, no additionalProperties); nullable types replace optional.
- Field descriptions are part of the prompt; vague names produce vague values.
- Valid JSON is not correct data; cross-check totals and dates in code.
- Long documents: extract per section and merge, rather than one huge schema call.
