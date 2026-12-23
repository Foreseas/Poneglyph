---
name: design-kafka-topic-partitioning
description: "Use this when creating Kafka topics or choosing message keys. Covers ordering per key, partition count sizing and the cost of increasing it later, hot partitions from skewed keys, replication factor and min.insync.replicas with acks=all, retention vs compaction, and message size limits."
metadata:
  version: "1.0.0"
  tags: "kafka, partitioning, message-key, ordering, replication, min-insync-replicas, log-compaction"
  example-task: "Design topics for order events: per-order ordering needed, 20k msg/s peak, must not lose acknowledged writes."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Design kafka topic partitioning

## Decision table

| Situation | Do |
| --- | --- |
| Ordering per entity | key = entity id; ordering only holds within a partition |
| Partition count | from target throughput / per-partition consumer throughput, with headroom; increases remap keys |
| Durability | replication.factor=3, min.insync.replicas=2, producer acks=all, enable.idempotence=true |
| Latest state per key (changelog) | cleanup.policy=compact |

## Commands and code

```bash
kafka-topics --create --topic orders --partitions 24 --replication-factor 3 \
  --config min.insync.replicas=2 --config retention.ms=604800000 --bootstrap-server b:9092
# producer: acks=all enable.idempotence=true max.in.flight.requests.per.connection<=5
```

## Pitfalls

- Adding partitions changes which partition a key maps to; per-key ordering breaks across the change.
- A few huge customers as keys create hot partitions; add a sub-key or salting where ordering allows.
- acks=all with min.insync.replicas=1 is not durable.
- Default max message size is about 1 MB; large payloads belong in object storage with a pointer.
