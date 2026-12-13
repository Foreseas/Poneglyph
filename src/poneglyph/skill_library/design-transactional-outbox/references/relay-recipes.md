# Relay recipes for a transactional outbox

Concrete schedules that lose or invent events, and query and schema shapes
that avoid them. Postgres syntax is used where a database matters; the ideas
carry over to other engines with a commit-ordered log.

## 1. Publish inside the transaction (ghost event)

```
T: BEGIN; INSERT order 7; publish OrderPlaced(7) -> broker ack
T: constraint violation -> ROLLBACK
Consumer: ships order 7, which does not exist
```

The broker accepted a message for state that never committed.

## 2. Publish after commit (lost event)

```
T: BEGIN; INSERT order 7; COMMIT
Process: OOM-killed / deploy SIGTERM / broker timeout
Nobody publishes OrderPlaced(7); nothing records that it was owed
```

An `on_commit` hook has the same window; it is in memory only.

## 3. Polling by id (silent skip)

```
T1: BEGIN; INSERT outbox id=41 ...           (still open)
T2: BEGIN; INSERT outbox id=42; COMMIT
Relay: SELECT ... WHERE id > 40 -> sees 42; publish; checkpoint 42
T1: COMMIT                                    (41 now visible)
Relay: SELECT ... WHERE id > 42 -> 41 is never read
```

Ids are assigned at insert, visibility arrives at commit. No error, no log
line, the event is gone. Rolled-back transactions also leave ids that will
never appear, so "wait until 41 shows up" can hang forever.

## 4. Parallel relay workers (reorder)

```
Outbox: 50 OrderPlaced(7), 51 OrderCancelled(7)
Worker A: SELECT ... FOR UPDATE SKIP LOCKED -> 50 (slow network)
Worker B: SELECT ... FOR UPDATE SKIP LOCKED -> 51, publishes first
Consumer: cancels an order it has not seen, then creates it
```

## 5. Relay crash before checkpoint (duplicate)

```
Relay: publish 60 -> broker ack; crash before marking 60 published
Relay restart: publishes 60 again
```

Expected and harmless only if consumers deduplicate by event id.

## Outbox schema (polling, Postgres)

```sql
CREATE TABLE outbox (
  position        bigserial PRIMARY KEY,         -- order within a transaction
  transaction_id  xid8 NOT NULL DEFAULT pg_current_xact_id(),
  event_id        uuid NOT NULL UNIQUE,          -- consumer dedup key
  aggregate_type  text NOT NULL,                 -- topic routing
  aggregate_id    text NOT NULL,                 -- message key / partition
  event_type      text NOT NULL,
  payload         jsonb NOT NULL,
  created_at      timestamptz NOT NULL DEFAULT now()
);
```

## Commit-safe polling horizon (Postgres 13+)

```sql
SELECT position, transaction_id, event_id, aggregate_type,
       aggregate_id, event_type, payload
FROM outbox
WHERE ((transaction_id = :last_txid AND position > :last_position)
       OR transaction_id > :last_txid)
  AND transaction_id < pg_snapshot_xmin(pg_current_snapshot())
ORDER BY transaction_id, position
LIMIT 100;
```

Only rows from transactions older than every still-running transaction are
read, so a later commit can never insert a row "behind" the checkpoint.
Store the checkpoint (last_txid, last_position) after publishing, ideally in
the same database. Trade-off: a long-running or idle-in-transaction session
pauses the relay; alert on `now() - created_at` of the oldest unread row and
on long transactions rather than removing the horizon.

## Published-marker polling (no global order needed)

```sql
-- claim a batch for one aggregate shard owned by this worker
SELECT ... FROM outbox
WHERE published_at IS NULL AND shard = :my_shard
ORDER BY aggregate_id, position
LIMIT 100
FOR UPDATE SKIP LOCKED;
-- publish in order per aggregate, then
UPDATE outbox SET published_at = now() WHERE position = ANY(:done);
```

Late commits are picked up because the filter is "not yet published", not a
moving id. Ordering holds only if each aggregate has one owner (shard by hash
of aggregate_id) and a failed row blocks later rows of the same aggregate.
Index `(shard, published_at) WHERE published_at IS NULL` and delete published
rows on a schedule.

## Log-based CDC (Debezium-style)

- Capture only the outbox table. Route by aggregate type to a topic, use
  aggregate id as the message key, carry the event id as a header.
- Insert-then-delete in the same transaction keeps the table empty; the
  router drops delete operations and emits no tombstones for them.
- Logical decoding emits changes after commit and in commit order, so the
  sequence-gap problem of polling does not arise.
- A stopped connector keeps its replication slot: the primary retains WAL
  until it is consumed. Cap retention (`max_slot_wal_keep_size` on Postgres
  13+), alert on slot lag and inactive slots, and have a runbook for
  re-snapshotting if the slot is dropped.
- Enable idempotent production on the broker client so producer retries do
  not reorder or duplicate within a partition.

## Consumer inbox

```sql
CREATE TABLE processed_events (
  event_id     uuid PRIMARY KEY,
  processed_at timestamptz NOT NULL DEFAULT now()
);
-- in one transaction with the effect:
INSERT INTO processed_events(event_id) VALUES (:id)
  ON CONFLICT DO NOTHING RETURNING event_id;   -- no row returned -> duplicate, skip
-- apply effect, COMMIT
```

Delete inbox rows only once the broker can no longer redeliver them (older
than the committed offset plus retention). Effects outside the consumer's
database get the event id as their idempotency key.

## Crash test checklist

- Kill between business commit and relay pickup: event still delivered.
- Throw after emitting, before commit: nothing delivered.
- Kill relay after broker ack, before checkpoint: one duplicate, ignored.
- Two transactions committing out of id order: both delivered.
- Two events for one aggregate under concurrent relay workers: order kept.
- Broker or connector down during writes, then restored: backlog drains in
  per-aggregate order, lag alert fired and cleared.
