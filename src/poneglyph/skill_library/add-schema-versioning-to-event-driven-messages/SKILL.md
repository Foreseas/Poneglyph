---
name: add-schema-versioning-to-event-driven-messages
description: "use this when evolving JSON, Avro, or Protobuf events published to Kafka, RabbitMQ, SQS, or webhooks so producers and consumers can deploy independently without deserialization crashes. Not for synchronous REST URL versioning."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, event-driven, schemas, versioning, kafka, architecture"
  example-task: "You need to rename `price` (float) to `amount_cents` (integer) on an `order.created` event consumed by 4 independent services without downtime."
---
# Version event-driven message schemas safely without breaking consumers

## When to use / not
- Use whenever changing fields, types, or semantics of asynchronous domain events or message-queue payloads.
- Not for internal in-memory function signatures or single-binary structs with no persistent queues.

## Steps
1. **Include explicit metadata in every event envelope:** `event_id` (UUID), `event_type` (e.g., `order.created`), `schema_version` (integer or SemVer), `occurred_at` (UTC ISO-8601), and `data` payload.
2. **Follow additive-only (backwards-compatible) evolution by default:** adding optional fields with sensible defaults is safe; **never** silently rename a field, remove a required field, or change a field's data type in place.
3. **Match compatibility mode to rollout order:** use **FORWARD** compatibility (consumers ignore unknown fields) for producer-first deployments, **BACKWARD** compatibility for consumer-first deployments, and **FULL** compatibility when either side deploys first.
4. **Use the expand-and-contract pattern for breaking changes:** (1) **Expand:** add the new field (`amount_cents`) alongside the old (`price`) and dual-write both; (2) **Migrate:** update and deploy all consumers to read `amount_cents`; (3) **Contract:** once telemetry/logs confirm zero reads of the old field (and old queued messages have drained), stop writing `price` in a new major event version (`order.created.v2`).
5. **Validate schemas in CI and test replay separately:** enforce `FORWARD`, `BACKWARD`, or `FULL` compatibility with a schema registry or `buf breaking`, and run a dedicated replay test against archived historical events before contracting old versions.
6. Keep a **dead-letter queue (DLQ)** for poison/unparseable messages with alerting so one malformed event never blocks an entire partition.

## Pitfalls
- Forgetting in-flight messages already sitting in queues/topics or retained for replay—deploying a consumer that drops v1 support before the queue drains breaks replay.
- Changing a field's *meaning* (e.g., dollars to cents, or gross to net) while keeping the same field name and type—passes schema validation while silently corrupting money.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
