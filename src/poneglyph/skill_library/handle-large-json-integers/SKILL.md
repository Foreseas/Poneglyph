---
name: handle-large-json-integers
description: "Use this when JSON carries 64-bit IDs, money in minor units or counters that JavaScript or other float-based parsers read. Covers the 2^53 limit, sending IDs as strings, parsing with BigInt or lossless parsers, and framework settings in Go, .NET, Java and Python."
metadata:
  version: "1.0.1"
  tags: "json-numbers, bigint, int64, precision, javascript, number-max-safe-integer, ids"
  example-task: "Our Go API returns snowflake IDs as JSON numbers; the React app shows IDs that end in 00 and fetches the wrong records. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle large json integers

## Decision table

| Situation | Do |
| --- | --- |
| 64-bit IDs | serialize as strings in JSON (Go `json:",string"`, protobuf JSON already maps int64 to string) |
| Must accept numbers from others | parse with a lossless parser (json-bigint, lossless-json) or JSON.parse reviver with source text (newer engines) |
| Money | integer minor units as string, or as number only if the absolute value stays below 2^53 (refunds too), or decimal string |
| Detect issues | Number.isSafeInteger(x) checks in tests |

## Commands and code

```go
type Order struct {
    ID     int64  `json:"id,string"`
    Amount string `json:"amount"` // decimal as string
}
// .NET: JsonNumberHandling.WriteAsString; Java Jackson: @JsonSerialize(using = ToStringSerializer.class)
// JS: Number.MAX_SAFE_INTEGER === 9007199254740991
```

## Pitfalls

- The corruption is silent: JSON.parse rounds 9007199254740993 to 9007199254740992.
- Python json handles big ints fine, so backend tests pass while browsers fail; test in the consuming runtime.
- Changing number to string is a breaking API change; version it or add a new field.
- Databases returning NUMERIC as float in drivers cause the same loss.
