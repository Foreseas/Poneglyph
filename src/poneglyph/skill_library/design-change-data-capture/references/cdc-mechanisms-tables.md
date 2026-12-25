# Change data capture mechanism tables

Companion to `design-change-data-capture`. Behaviors follow Debezium PostgreSQL
connector docs (snapshots, tombstones, replica identity), Debezium Outbox Event
Router SMT docs, PostgreSQL logical decoding / `pg_replication_slots`, MySQL
ROW binlog + AWS DMS MySQL CDC guidance, and Kleppmann CDC framing (ordered
committed change feed from the primary). "Lab" names, here and in SKILL.md,
refer to the author's own local tests (41 checks); the test file is not part of
this library.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Raw business-table INSERT/UPDATE/DELETE via WAL/binlog; snapshots; tombstones; column filter/mask; slot/WAL ops; CDC offsets; raw vs outbox decision | **this skill** |
| App writes domain events to outbox in same TX; dual-write fix; polling/log relay of *outbox* rows; consumer inbox for those events | `design-transactional-outbox` |
| HTTP Idempotency-Key / request dedup store | `design-idempotency-keys` |
| Public event/API schema evolution | `evolve-api-contracts` |
| Live DDL / expand-contract table migrations | `migrate-live-schemas` |
| Poison/DLQ terminal policy on CDC topics | `design-dead-letter-and-poison-messages` |
| Cache TTL / explicit invalidation API design | `design-cache-invalidation` |

## Raw CDC vs outbox vs both

| Need | Prefer | Why |
| --- | --- | --- |
| Search index / cache / warehouse mirror of *current rows* | Raw CDC | Snapshot + stream of table state; key = PK |
| Named domain facts (`OrderPlaced`) stable under column renames | Outbox | Payload is explicit API; Event Router SMT |
| Both projections and domain workflows | Both | Separate include-lists: business tables vs outbox table + SMT |
| Fix dual-write of app→DB and app→broker | Outbox skill | Not solved by capturing random tables alone |

## Snapshot modes (Debezium-shaped)

| Mode | Behavior | Use when |
| --- | --- | --- |
| `initial` (default) | Snapshot if no offsets; then stream from recorded LSN/pos | First deploy |
| `initial_only` | Snapshot then stop | One-shot seed |
| `no_data` (formerly `never`) | Stream only from slot creation / stored offset | Proven WAL still holds all needed changes; cutovers |
| `when_needed` | Snapshot if offsets missing or log position gone | Safer auto-recover |
| `always` | Snapshot every start | After failover when WAL continuity unsure |
| Incremental / ad-hoc | Chunked READ events + live stream; snapshot window dedup | Add table or rebuild topic without full stop |

Invariant: snapshot position and stream start must meet so concurrent commits are not lost (lab snapshot-stream / snapshot-gap).

## Delete and compaction

| Knob | Effect | Anti-pattern |
| --- | --- | --- |
| `op=d` delete event | Consumer removes row / document | Ignoring deletes → zombie docs |
| `tombstones.on.delete=true` | Null-value record same key for Kafka compaction | Compacted topic without tombstones keeps stale values |
| Postgres `REPLICA IDENTITY FULL` | Full `before` on UPDATE/DELETE | DEFAULT on a published table without a PK: PostgreSQL rejects its UPDATEs and DELETEs with an error |
| PK change | DELETE(+tombstone) old key + CREATE new key | Expecting single UPDATE event |
| Truncate `op=t` | Skipped by default (`skipped.operations=t`); with `none` it arrives without a key, order not guaranteed across partitions | Assuming a truncate empties the derived stores |

## Column contract and leakage

| Control | Role |
| --- | --- |
| `column.include.list` / `column.exclude.list` | Limit public projection |
| Mask / hash / redact SMT | PII must not appear even in include set |
| Treat remaining columns as versioned API | Renames/types break consumers (`evolve-api-contracts`) |
| Outbox payload column | Deliberate event schema instead of table dump |

## Slot and WAL / binlog retention

| Signal | Meaning | Action |
| --- | --- | --- |
| `restart_lsn` lag vs `pg_current_wal_lsn` | WAL bytes pinned by slot | Alert before cap |
| `confirmed_flush_lsn` not advancing | Consumer not acking | Page connector owners |
| `max_slot_wal_keep_size` finite | Prefer invalidate over disk-full | Runbook: drop slot, recreate, re-snapshot |
| `wal_status=lost` | Required WAL gone; `invalidation_reason` names the cause | No catch-up; re-seed |
| `idle_replication_slot_timeout` (PostgreSQL 18+, off by default) | Drops slots that nobody reads | Set above the longest planned connector pause |
| MySQL binlog retention / `binlog_expire_logs_seconds` | Same class of risk | Retain ≥ RPO; monitor DMS/connector lag |
| Idle slot + heartbeats | Advance when quiet | Avoid false "healthy" while LSN stuck |

## Delivery guarantees

| Pattern | Outcome |
| --- | --- |
| Produce then crash before offset commit | At-least-once duplicate |
| Offset stored first, then crash before produce (self-written readers; Kafka Connect stores it afterwards) | Loss |
| Kafka Connect exactly-once source support (3.3+, distributed) + idempotent/TX sink | Approach exactly-once *effects* |
| Consumer inbox by source LSN or (table, pk, lsn) | Safe under redelivery |

## Primary sources

| Source | What it anchors |
| --- | --- |
| Debezium PostgreSQL connector (stable docs) | Snapshots, streaming, replica identity, delete + tombstone, truncate |
| Debezium Outbox Event Router SMT | Contrast: outbox-only capture + SMT vs raw tables |
| PostgreSQL logical decoding / `pg_replication_slots` | Slot pins WAL; `restart_lsn`, `wal_status`, invalidation |
| AWS DMS MySQL CDC source guidance | ROW binlog, FULL row image, retention |
| Kleppmann CDC talks / DDIA stream chapters (public summaries) | DB as source of truth; snapshot + log; derived stores |

## Counterexamples (lab-backed)

| Bad design | What happens | Lab theme |
| --- | --- | --- |
| Stream without snapshot position | Concurrent inserts missing | snapshot-gap |
| Compacted topic, no tombstones | Deleted keys resurrect | tombstone |
| Publish all columns | PII + brittle renames | schema-leak / column-filter |
| Unmonitored slot, unlimited retain | Disk full or slot lost | slot-retention |
| Trust "exactly once" CDC | Duplicates or loss on crash | offset-dup / offset-loss |
| Raw CDC for `OrderPlaced` workflows | Column rename breaks saga | raw-vs-outbox |
| STATEMENT binlog | No reliable row images | binlog-row |
