# Change classification

Use this table while diffing an old and a new contract. "Safe" assumes
tolerant readers that ignore unknown fields; a strict reader turns several
safe rows into breaking ones (see the last column). Sources: Google AIP-180,
protobuf.dev best practices, buf breaking rules, Confluent schema evolution,
Stripe API versioning, Ian Robinson's consumer-driven contracts.

## Per change

| Change | Source | Wire / JSON | Semantic | Safe alternative or condition |
| --- | --- | --- | --- | --- |
| Add optional response field | safe | safe | usually safe | Breaks strict readers (closed schema, fail-on-unknown, full XSD validation, some generated clients). Check consumer contracts first. |
| Add optional request field | safe | safe | safe only if absence keeps old behaviour | Default must equal pre-existing behaviour, including for clients that never send it. |
| Add required request field | safe to compile | breaks old clients | breaks | Add as optional with server-side default; document it as required for new clients. |
| Remove field, method, enum value, endpoint | breaks generated code | old data and clients break | breaks | Deprecate, measure usage, remove at a new major version or zero usage; reserve protobuf number and name. |
| Rename field or enum value | breaks | binary protobuf safe, JSON breaks | breaks | Add new name alongside, accept and emit both, define precedence if both are sent; protobuf enum: add alias last, swap order after all parsers have it, delete old after all serializers have it. |
| Change field type (even wire compatible) | breaks | may parse, may lose data | breaks | New field with new type; populate both. |
| Repeated to scalar | breaks | data loss (last value wins or all lost) | breaks | New field. Scalar to repeated is only binary safe in some encodings, never in JSON. |
| Move field into or out of oneof / union | breaks (Go stubs etc.) | risky | breaks | New field. |
| Reuse deleted field number or name | n/a | corrupts old messages | breaks | Never. Keep `reserved` forever. |
| Add enum value used in requests only | safe | safe | safe | Server must handle it. |
| Add enum value in responses or events | safe | open enums safe, closed enums map to unknown | breaks exhaustive switches | Document the enum as open, keep `X_UNSPECIFIED = 0`, require an unknown branch in clients, or gate the value on client version. |
| Change default value | safe to compile | readers on both sides of the change disagree | breaks | New field or new version. |
| Change whether defaults or nulls are serialized | safe | changes field presence | breaks presence checks | Keep serialization identical within a version. |
| Change value format or construction (ID length, IPv4 to IPv6, timestamp precision, casing) | safe | parses | breaks parsers, storage columns, validation | New field or new version; give long notice for ID length changes. |
| Raise string length or numeric range limit on output | safe | safe | breaks clients that store or validate it | Treat as breaking; announce well ahead. |
| Tighten input validation | safe | safe | rejects previously accepted requests | Log would-be rejections first, contact callers, then enforce, or enforce only in a new version. |
| Add pagination or a limit to an unbounded list | safe | safe | old clients silently see partial results | Default page size must preserve old behaviour for old clients, or paginate only on a new endpoint or version. |
| Change list ordering, error codes, error texts, retry or rate-limit behaviour | safe | safe | often breaks (Hyrum's law) | Treat as breaking unless documented as unspecified and telemetry shows no reliance. |
| Sync operation becomes async, or new side effect | safe | safe | breaks | New endpoint or version. |
| Move protobuf definition to another file or package | breaks C++/Python imports | wire safe | safe | Keep location; buf FILE category catches it. |

## Compatibility mode and upgrade order

| Mode | Guarantee | Upgrade order | Typical use |
| --- | --- | --- | --- |
| Backward | new reader reads old data | consumers first, then producers | default for event streams so consumers can rewind |
| Backward transitive | new reader reads all retained versions | consumers first | replayed topics, stored files, protobuf in registries |
| Forward | old reader reads new data | producers first, and old data must no longer be read | consumers that upgrade slowly, no replay |
| Full / full transitive | both directions | any order | independent teams, long-lived clients |
| None | no checks | lockstep only | move the incompatible shape to a new topic or event type instead |

For request and response APIs: requests need backward compatibility on the
server, responses need forward compatibility in old clients. Check every
deploy state, including a rollback of whichever side shipped last.

## Deprecation and retirement timeline

1. Additive change ships; old and new both accepted and emitted.
2. Telemetry per element and client identity is live and baselined.
3. Deprecation announced: changelog, docs, SDK deprecation markers,
   `Deprecation` header with date, `Link: <docs>; rel="deprecation"`,
   `Sunset` header with a date not earlier than the deprecation date.
4. Direct contact with every client still observed using the element.
5. Short scheduled brownouts with clear error messages pointing to the
   migration guide; escalate duration as the sunset approaches.
6. Removal only when usage has stayed at zero for the agreed window or
   the sunset date has passed with remaining callers informed; reserve
   identifiers; keep the transformation or alias code removal as a
   separate, revertible change.

## Consumer contract checklist

- Each known consumer states the requests it sends and the response or
  message fields, types and values it actually relies on, not the whole
  schema.
- The provider runs all consumer contracts in its own build and blocks a
  change that violates one; a violation starts a conversation with that
  consumer, not a silent workaround.
- Contracts are versioned with the consumer release they belong to and
  retired when that release has no traffic.
- Contract tests complement, not replace, the structural schema-diff gate
  and review for semantic changes.
