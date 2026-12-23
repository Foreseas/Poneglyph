---
name: deduplicate-event-streams
description: "Use this when events can be delivered more than once (at-least-once brokers, retries, client resends) and consumers must not double count. Covers stable event ids, dedup stores with TTL, sinks that apply each event once, the scope of the Kafka exactly-once producer and transactions, and windowed dedup in stream processors."
metadata:
  version: "1.0.1"
  tags: "deduplication, exactly-once, at-least-once, kafka-transactions, dedup-consumer, event-id, streaming"
  example-task: "Our Kafka consumer occasionally double-counts purchases after rebalances. Make processing effectively exactly-once."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Deduplicate event streams

## Decision table

| Situation | Do |
| --- | --- |
| Every event | producer-assigned stable id (UUID at creation, not at send) |
| Sink is a database | record processed ids in the same transaction as the effect (unique constraint) |
| Kafka to Kafka | idempotent producer + transactions, read_committed consumers, auto-commit off, offsets via sendOffsetsToTransaction (exactly-once within Kafka only) |
| High volume dedup | keyed state with TTL in the stream processor (Flink, Kafka Streams) |

## Commands and code

```sql
BEGIN;
INSERT INTO processed_events (event_id) VALUES (:id) ON CONFLICT DO NOTHING RETURNING 1;
-- if no row returned: already processed, ROLLBACK and skip
UPDATE balances SET amount = amount + :x WHERE account = :a;  -- require "UPDATE 1", else roll back
COMMIT;
```

## Pitfalls

- Kafka exactly-once does not cover side effects in external systems (databases, HTTP calls).
- IDs generated on retry (in the send loop) defeat dedup.
- Dedup tables need retention; keep ids at least as long as the maximum redelivery window.
- Committing offsets before processing loses events; committing after duplicates on crash; dedup handles the latter.
