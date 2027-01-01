---
name: design-change-data-capture
description: "Capture inserts, updates, and deletes from business tables via the database write-ahead / binlog (logical decoding, replication slots, ROW binlog) so search indexes, caches, analytics, replicas, and migrations stay consistent without dual-writing from the app: run an initial (or incremental) snapshot tied to a log position, stream committed row events with delete+tombstone semantics for compaction, filter/mask columns so internal schema is not the public contract, operate slot/WAL retention and connector lag, treat connector offsets as at-least-once unless the sink is transactional, and choose raw table CDC vs transactional outbox vs both (outbox Event Router SMT for domain events). Distinct from design-transactional-outbox (which owns app-written outbox rows and dual-write fixing). Python lab 41/41."
metadata:
  version: "1.0.3"
  tags: "change-data-capture, CDC, debezium, logical-decoding, replication-slot, WAL, binlog, pgoutput, initial-snapshot, incremental-snapshot, ad-hoc-snapshot, snapshot-mode, tombstone, tombstones.on.delete, delete-event, replica-identity, column.exclude.list, column.include.list, schema-as-contract, connector-lag, max_slot_wal_keep_size, wal-retention, confirmed_flush_lsn, restart_lsn, connector-offsets, at-least-once-cdc, exactly-once-sink, AWS-DMS, MySQL-ROW-binlog, binlog_row_image, outbox-event-router, raw-cdc-vs-outbox, kleppmann-cdc, search-index-sync, cache-invalidation-cdc, analytics-pipeline"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "We need Elasticsearch and a warehouse to mirror orders/customers from Postgres without the app dual-writing; deletes must compact away, PII columns must not leave the DB, and a stalled connector must not fill pg_wal. Design raw table CDC with snapshot+stream, tombstones, column filters, slot retention alerts, and decide when domain events still need an outbox."
  resources: "references/cdc-mechanisms-tables.md"
  status: "verified"
  verified-by: "compared the snapshot, delete, truncate, key, publication, signal, heartbeat, outbox router and exactly-once rules with the Debezium 3.8 documentation, the slot, publication and WAL rules with the PostgreSQL 17 and 19 manuals, and the binlog rules with the MySQL 8.4 manual and AWS DMS"
  sources-checked: "2026-12-25"
  not-checked: "the results of the author's own lab tests, whose files are not in this library"
---

# Design change data capture

Use when **business tables** must drive downstream systems from the database
log: search indexes, caches, analytics warehouses, read replicas, zero-downtime
migrations, audit trails, or materialised views. Also use when reviewing a
Debezium / DMS / binlog consumer that skipped the initial snapshot, omitted
delete tombstones, exposed every column as a public event, or left a
replication slot unmonitored until WAL filled the disk. Inputs are which
tables and columns may leave the database, whether consumers need historical
backfill or only live changes, delete/compaction requirements, acceptable lag,
and who operates the connector and slots. Produce: snapshot+stream design,
event envelope and keying, delete/tombstone policy, column filter/mask
contract, slot/WAL and offset operations, consumer idempotency expectations,
and an explicit **raw CDC vs outbox vs both** decision.

**Cross-skill ownership.** Writing versioned **domain/integration events** into
an outbox table in the same transaction as business state, fixing dual writes,
gap-safe polling relays, and consumer inbox dedup for those events belong to
`design-transactional-outbox`. That skill already mentions Debezium as *one*
way to *relay outbox rows*; it does not own raw business-table capture,
snapshots, tombstones for table deletes, or slot ops as a primary topic.
HTTP Idempotency-Key stores are `design-idempotency-keys`. Event and table
schema evolution for consumers who cannot redeploy with you is
`evolve-api-contracts` / `migrate-live-schemas`. Poison/terminal broker
policy for CDC topics is `design-dead-letter-and-poison-messages`. Cache TTL
and explicit invalidation APIs are `design-cache-invalidation` — CDC can *feed*
invalidation but does not replace it. **This skill owns raw table CDC:**
log-based capture of INSERT/UPDATE/DELETE from business tables, initial and
incremental snapshots, delete/tombstone semantics, schema-as-contract leakage
and column filtering/masking, connector lag and replication-slot/WAL retention
operations, connector offset delivery guarantees, and choosing raw CDC versus
outbox versus both (including Debezium Outbox Event Router SMT for domain
events while raw CDC feeds projections).

## Knowledge that changes decisions

- **CDC is an ordered stream of committed row changes from the database log,
  not a second app write.** Kleppmann / DDIA framing: treat the primary
  database as source of truth and derived stores as followers of its change
  feed. Dual-writing from the application to DB *and* Elasticsearch (or
  Kafka) recreates the dual-write failure window that the outbox skill fixes
  for *events*; raw CDC fixes the same class of inconsistency for *row state*
  by reading WAL/binlog after commit (Debezium Postgres/MySQL; AWS DMS CDC;
  lab snapshot-stream).

- **WAL/binlog is not a complete history — first connect needs a snapshot tied
  to a log position.** PostgreSQL purges WAL; MySQL expires binlogs. Debezium
  default `snapshot.mode=initial` takes a consistent snapshot, records the LSN
  (or binlog file/pos), then streams from that point so concurrent commits are
  not missed. Snapshot without recording position, or `no_data` when history
  is gone, silently omits rows (lab snapshot-gap). Incremental / ad-hoc
  snapshots (signaling table or Kafka signal) re-seed a table in chunks while
  streaming continues, using a snapshot window to resolve READ vs live
  UPDATE/DELETE collisions (Debezium incremental snapshot docs; lab
  incremental-window).

- **Deletes need an explicit consumer contract: delete event plus optional
  tombstone.** Debezium emits `op=d` with `before` (shape depends on Postgres
  `REPLICA IDENTITY`) and, when `tombstones.on.delete=true`, a follow-up record
  with the same key and **null value** so Kafka log compaction can drop prior
  versions. Without tombstones, compacted topics retain stale values forever
  for deleted keys (lab tombstone). Primary-key updates are not in-place
  UPDATEs in the stream: Debezium emits DELETE(+tombstone) for the old key and
  CREATE for the new key. TRUNCATE is skipped by default
  (`skipped.operations=t`): after a truncate on the source, every derived
  store silently keeps its old rows. Either forbid TRUNCATE on captured
  tables (do not grant the privilege) or set `skipped.operations=none` and
  handle `op=t`, which has no key and so no ordering guarantee on topics with
  several partitions.

- **Raw CDC publishes the table shape as a de-facto public API.** Renaming a
  column, changing a type, or adding an internal flag becomes a breaking
  change for every search/analytics consumer (Hyrum / evolve-api-contracts).
  Prefer `column.include.list` / `column.exclude.list` (and mask or hash PII
  before the topic) so only a deliberate projection leaves the DB. Domain
  events with stable names and payloads belong in an **outbox**; use Debezium
  Outbox Event Router SMT on the outbox table only, not as a substitute for
  thinking about the contract (lab schema-leak, column-filter).

- **Postgres `REPLICA IDENTITY` controls how much "before" state UPDATE/DELETE
  carry.** `DEFAULT` gives primary-key before-images. A table without a
  primary key is a production risk, not only a data gap: once it is in a
  publication that replicates updates and deletes, PostgreSQL rejects every
  UPDATE and DELETE on it with an error, so switching CDC on breaks the
  application. Debezium's default `publication.autocreate.mode=all_tables`
  asks for a publication `FOR ALL TABLES` and pulls in every such table; use
  `filtered`, and give tables without a key `REPLICA IDENTITY FULL` or
  `USING INDEX` first. `FULL` includes all columns (costlier WAL) and is also
  required when consumers must see non-key before values. MySQL CDC needs
  `binlog_format=ROW` (the default; the setting is deprecated in 8.4) and
  `binlog_row_image=FULL`; STATEMENT/MIXED formats do not give reliable row
  images for CDC (AWS DMS MySQL source guidance; lab replica-identity,
  binlog-row).

- **Replication slots pin WAL until the consumer advances — operate them or
  they fill the disk or self-invalidate.** A logical slot's `restart_lsn`
  retains WAL; `confirmed_flush_lsn` advances only after durable ack. Unbounded
  `max_slot_wal_keep_size=-1` plus a stalled connector fills `pg_wal` until the
  primary refuses writes. A finite cap invalidates the slot
  (`wal_status=lost`) and **requires drop + recreate + re-snapshot** — there
  is no in-place catch-up once WAL is gone (PostgreSQL `pg_replication_slots`;
  lab slot-retention). Alert on slot lag bytes, safe_wal_size, and connector
  millisecond lag before either failure mode. PostgreSQL 18 can also drop
  slots by idle time (`idle_replication_slot_timeout`, off by default). From
  PostgreSQL 17 on a slot can follow a failover to the standby (Debezium
  `slot.failover=true`); without that, plan a new slot and a new snapshot
  after every failover.

- **Connector delivery is at-least-once by default.** Kafka Connect stores
  the LSN/binlog offset after the records were written. Crash after produce,
  before offset commit → redelivery. A self-written reader that stores its
  offset before producing gets the opposite, **loss**. With Kafka Connect 3.3
  or later in distributed mode, the Debezium source connectors can write
  records and offsets in one Kafka transaction
  (`exactly.once.source.support=enabled` on all workers,
  `exactly.once.support=required` on the connector). That keeps duplicates out
  of the topic for consumers that read committed records only; Debezium itself
  points to open Kafka issues, and the effect in the sink still needs
  idempotent or transactional handling, or an inbox keyed by source LSN or
  primary key + op (lab offset-dup, offset-loss; `design-idempotency-keys`).

- **Choose raw CDC, outbox, or both by what you are publishing.** Raw CDC:
  projections of *current row state* (search, cache hydrate, warehouse, online
  migration). Outbox: *intent / domain facts* with stable event types, aggregate
  keys, and payloads that must not change when an internal column is renamed.
  Both: outbox table captured with Event Router SMT for domain topics *and*
  separate connectors (or include-lists) for raw tables feeding projections.
  Do not use raw CDC as a cheap substitute for designed events when consumers
  encode business workflows (lab raw-vs-outbox).

## Method

1. List downstream needs per table: full re-seed vs live-only, delete
   semantics, max lag, PII columns that must never leave, and whether consumers
   need stable domain event names or only row mirrors.
2. Decide ownership: raw CDC, outbox, or both. If domain workflows depend on
   named events, add or keep an outbox (`design-transactional-outbox`) and
   configure Outbox Event Router only on that table; do not route business-table
   CDC through the outbox SMT.
3. Enable log prerequisites: Postgres `wal_level=logical` (from version 19
   `replica` is enough, the server raises the effective level when the first
   logical slot is created), publication/slot,
   dedicated replication user with least privilege; MySQL ROW binlog + FULL
   row image + retention ≥ recovery RPO; cloud DMS equivalents.
4. Configure snapshot: `initial` (or `when_needed`) for first connect; plan
   incremental/ad-hoc signals for adding tables or rebuilding topics; never
   start `no_data` unless WAL/binlog still holds every needed change.
5. Define the emitted contract: topic naming, message key = primary key (or
   documented surrogate), envelope fields consumers may rely on, column
   include/exclude/mask, `tombstones.on.delete`, replica identity / binlog
   image, and truncate handling. Treat the remaining column set as a versioned
   API (`evolve-api-contracts`).
6. Wire consumers for at-least-once: upsert by primary key, apply deletes /
   tombstones, ignore duplicate LSN or (pk, op, source.ts) with an inbox or
   idempotent sink; route poison records per
   `design-dead-letter-and-poison-messages`.
7. Operate slots and lag: finite `max_slot_wal_keep_size` (or cloud retention),
   alerts on retained WAL bytes and connector lag, runbook for slot lost →
   recreate + snapshot, heartbeats so idle slots still advance, drop unused
   slots promptly.
8. Prove with tests: snapshot+concurrent write leaves no gap; delete+tombstone
   compaction removes key; excluded column absent from events; a TRUNCATE is
   refused or arrives downstream; UPDATE and DELETE still work on every
   published table; stalled
   consumer hits retention policy before disk-full (or alert fires); kill
   connector after emit before offset commit shows duplicate applied once;
   document raw-vs-outbox choice for each consumer class.

Read [the mechanism tables](references/cdc-mechanisms-tables.md) when you choose a
snapshot mode, the delete and compaction settings or the slot and binlog alerts.

## Boundaries and failure modes

Common failures: treating CDC install docs as the design (no snapshot, no
tombstones, no filters); using raw table CDC for domain workflows that need
stable event names; omitting snapshot position and missing concurrent writes;
`tombstones.on.delete=false` on compacted topics; DEFAULT replica identity /
non-ROW binlog yielding empty deletes; publishing password_hash and secrets
because include-lists were forgotten; renaming a column and breaking every
projection; unbounded replication slots filling disk; ignoring `wal_status=lost`
and hoping the connector "catches up"; assuming exactly-once without a
transactional sink; dual-writing from the app *in addition to* CDC and
fighting duplicates; applying Outbox Event Router to business tables;
publishing a table without a key; and not knowing that TRUNCATE is skipped.

Completion means every target table has a snapshot+stream path, delete and
column policy, operated slot/lag alerts, at-least-once consumer handling, and
a written raw-CDC vs outbox vs both decision that does not re-teach outbox
dual-write fixing as the main topic.
