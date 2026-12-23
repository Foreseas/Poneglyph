# Version event-driven message schemas safely without breaking consumers: background

## Notes
In Avro, provide defaults for evolved fields; in Protobuf (proto3), use explicit field presence (`optional`) rather than assuming universal defaults, and always mark removed field numbers and names `reserved` (`reserved 4;`) so tags are never reused.

## Result format
Versioned event envelope, CI schema-compatibility gate, and documented expand-and-contract rollout plan.

## Failure cases
- Unknown legacy consumer still depends on a deprecated field: inspect consumer group lag/offsets and schema-registry usage metrics before removing old fields.
- Incompatible event lands on a topic: route to DLQ with schema version + error reason rather than infinite crash-loop retries.

## Sources (checked 2026-12-23)
- Confluent Schema Registry Documentation, Schema Evolution and Compatibility Modes (https://docs.confluent.io/cloud/current/sr/fundamentals/schema-evolution.html)
- Protocol Buffers Documentation, Language Guide (proto3) (https://protobuf.dev/programming-guides/proto3/)
