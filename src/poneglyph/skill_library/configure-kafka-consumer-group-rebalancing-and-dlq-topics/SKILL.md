---
name: configure-kafka-consumer-group-rebalancing-and-dlq-topics
description: "use this when configuring Apache Kafka consumers to prevent stop-the-world rebalance storms and handle poison-pill messages cleanly with dead-letter queues (DLQ). Not for Kafka broker KRaft cluster installation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "backend, kafka, messaging, reliability, distributed-systems"
  example-task: "Switch a slow-processing Kafka consumer group to CooperativeStickyAssignor, tune poll intervals, and route poison pills to a DLQ."
---
# Configure Kafka consumer group rebalancing and DLQ topics

## When to use / not
- A Kafka consumer group suffers repeated rebalance loops, duplicate deliveries, or stalls permanently on a single malformed poison-pill record.
- You are sizing broker disk retention or configuring MirrorMaker cross-datacenter replication.

## Steps
1. Eliminate stop-the-world rebalances via one of two separate paths: either perform a two-phase rolling migration of the classic assignor to `CooperativeStickyAssignor` (first add alongside the existing assignor, then drop the old assignor), OR migrate to the new KIP-848 server-side consumer group protocol (`group.protocol=consumer`) per your broker upgrade guide.
2. Align `max.poll.interval.ms` and `max.poll.records` with REAL worst-case batch processing time: if processing 500 records can take 6 minutes while `max.poll.interval.ms` is 5 minutes, the broker kicks the consumer out and triggers an endless rebalance storm—lower `max.poll.records` so every poll loop finishes well inside `max.poll.interval.ms`.
3. Disable `enable.auto.commit` when you need at-least-once processing guarantees, commit offsets explicitly ONLY AFTER durable side effects succeed, and make downstream writes idempotent (because at-least-once WILL redeliver after crashes).
4. Separate transient errors (DB timeout -> bounded retry or retry topic with backoff) from non-retriable poison pills: intercept deserialization errors BEFORE record processing (e.g., `ErrorHandlingDeserializer`), route raw bytes safely to `<topic>.dlq` with metadata headers (origin topic, partition, offset, exception class—protecting sensitive payloads), and commit the consumer offset ONLY after the DLQ produce is acknowledged.
5. Monitor consumer lag per partition, rebalance rate, and DLQ ingress rate with alerts, and build a simple audited replay tool to re-drive DLQ events once bugs are fixed.

## Pitfalls
- Swallowing deserialization exceptions in an infinite retry loop, which blocks that entire partition forever while consumer lag climbs to millions.
- Leaving `enable.auto.commit=true` while processing records asynchronously in background threads—offsets commit before processing finishes, silently losing data on crash.
- Raising `max.poll.interval.ms` to 1 hour instead of reducing `max.poll.records`, which hides hung consumers for an hour.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
