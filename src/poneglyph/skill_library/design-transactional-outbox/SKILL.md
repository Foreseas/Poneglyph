---
name: design-transactional-outbox
description: "Make a local state change and the message or side effect it triggers happen together: write an outbox row in the same transaction, relay it to Kafka, RabbitMQ, SQS, webhooks or email with a checkpoint and ordering scheme, and have consumers deduplicate. Use when code publishes after commit, calls a broker inside a transaction, relies on after-commit hooks, or an existing outbox loses, reorders or duplicates events. Gives the traps models usually miss: polling by autoincrement id skips rows that commit late, SKIP LOCKED relays break per-aggregate order, Postgres replication slots fill the disk when the relay stops, Kafka idempotent producers do not dedupe across restarts, Debezium outbox routing, and cleanup that does not bloat the table."
metadata:
  version: "1.0.1"
  tags: "transactional-outbox, outbox, outbox-pattern, outbox-table, dual-write, dual-writes, dual-write-problem, lost-event, ghost-event, phantom-event, event-published-but-rollback, commit-then-publish, publish-after-commit, on-commit-hook, after-commit, message-relay, polling-publisher, outbox-poller, outbox-relay, change-data-capture, cdc, debezium, outbox-event-router, logical-decoding, wal, binlog, replication-slot, wal-bloat, sequence-gap, out-of-order-commit, skipped-events, xmin, pg-snapshot-xmin, xid8, skip-locked, per-aggregate-ordering, partition-key, aggregate-id, at-least-once, inbox, inbox-pattern, consumer-dedup, processed-messages, message-log, event-id, domain-events, integration-events, event-driven, microservices-events, saga-messaging, kafka-publish, rabbitmq-publish, sqs-publish, 2pc, xa-transaction, outbox-cleanup, outbox-backlog, outbox-lag, listen-to-yourself, coalescing, debezium, outbox-event-router, replication-slot, skip-locked, inbox-pattern, kafka-idempotence"
  requires: "code-reading, test-execution"
  example-task: "Our order service saves the order in Postgres and then publishes OrderPlaced to Kafka; sometimes shipping never hears about an order, and once it shipped an order whose transaction had rolled back. Make the event delivery reliable."
  resources: "references/relay-recipes.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text; Postgres sequence and replication-slot behaviour, Debezium outbox event router and Kafka producer idempotence from general knowledge, not re-read in this pass"
  not-checked: "Debezium configuration keys in the current release"
---

# Design transactional outbox

Inputs: the business write and each external effect, the database and its
log, the broker and its partitioning, the ordering consumers rely on,
acceptable lag and throughput. Output: outbox schema and write path, relay
design with ordering and checkpoints, consumer dedup contract, cleanup,
monitoring, crash tests.

## Decision rules

- Write the outbox row in the same database transaction as the business change; never publish inside the transaction (the message escapes a rollback) or after commit (lost on crash). After-commit hooks are the same "after commit" bug.
- Row contents: event id (UUID), aggregate type and id, event type, payload, schema version, created_at. The aggregate id becomes the partition key so per-aggregate order survives.
- Polling relay pitfall: `WHERE id > last_seen` on a sequence skips rows whose transaction committed later than a higher id. Use CDC from the log, or poll unpublished rows (`published_at IS NULL`) and mark them, or keep a safety lag and re-scan the window.
- Concurrency versus order: several relay workers with `FOR UPDATE SKIP LOCKED` publish one aggregate's events out of order. Either one relay per partition or shard by aggregate id; parallelize across aggregates, not within one.
- CDC relay (Debezium with the outbox event router SMT, or MySQL binlog readers): no polling load, real commit order. A Postgres logical replication slot retains WAL while the relay is down and can fill the disk; set `max_slot_wal_keep_size` (13+) and alert on slot lag.
- Delivery is at least once in every design. Kafka `enable.idempotence` (default on in modern clients) only dedupes retries within one producer session; consumers must dedupe by event id (inbox table or unique constraint in the same transaction as their effect).
- Cleanup: delete or archive published rows in small batches or drop daily partitions; one huge DELETE bloats the table and blocks vacuum.
- Monitor relay lag (oldest unpublished age), slot lag, publish errors, and dead rows; alert before consumers notice.
- Emails, webhooks and third-party calls go through the outbox too, with idempotency keys toward the provider.

## Method

1. List the effects; define the outbox schema and the in-transaction write.
2. Choose relay: CDC if available, else polling with the late-commit and ordering rules above; see [relay recipes](references/relay-recipes.md).
3. Define partition key, retry policy, and the poison-message path.
4. Define the consumer dedup contract and its storage.
5. Test: kill the app between write and commit, kill the relay after publish before mark, stop the relay for an hour, run two relays; no event is lost or invented, order per aggregate holds, duplicates are absorbed.

Background: [background](references/background.md).

## Boundaries

Dead-letter handling: dead letter skill. CDC pipelines in general: change
data capture skill. Sagas driven by events: saga compensation skill. Done
when the crash tests pass and lag is monitored.
