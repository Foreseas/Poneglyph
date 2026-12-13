# Design a transactional outbox: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when one operation changes local state and must also tell something
outside that transaction about it: publishing a domain or integration event
to Kafka, RabbitMQ, SQS or a webhook, sending an email or push, calling a
downstream service, updating a search index or cache from the primary
database, or driving the next step of a saga. Also use when reviewing code
that calls a broker inside a database transaction, publishes right after
`commit()`, hangs side effects on an `on_commit` or `after_commit` hook, or
already has an outbox table whose relay loses, reorders or duplicates
events. Inputs are the business write and every external effect it should
trigger, the database and its transaction log, the broker or target and its
partitioning, the ordering consumers rely on, acceptable end-to-end lag, and
current throughput. Produce the outbox schema and the write path that fills
it inside the business transaction, the relay design with its ordering and
checkpoint scheme, the consumer deduplication contract, cleanup and
monitoring, and a crash test that shows no event is lost or invented.

## Knowledge

Writing to two systems that share no transaction is a dual write, and every
ordering of the two calls has a failure window. Publish before or inside the
transaction and a rollback leaves a ghost event that downstream services act
on (the order ships, the transaction never committed). Publish after commit
and a crash, deploy, timeout or broker outage between the two leaves the
state changed and the event lost. An `on_commit` hook only narrows the window:
it runs in process memory after the commit, so a crash at that moment loses
the effect with no record that it was owed. Retrying the publish does not
close the window either, because the process that would retry is the one
that died. Distributed two-phase commit across database and broker is
usually unavailable (Kafka does not enlist in XA) and couples the service's
availability to both.

The outbox removes the second write from the request. The business rows and
an outbox row describing the event are inserted in the same local
transaction, so the event exists if and only if the state change committed.
A separate relay reads committed outbox rows and delivers them. The source
service keeps read-your-own-writes on its own data, and downstream
propagation becomes asynchronous and eventually consistent. The opposite
design, writing only to the broker and having the service consume its own
topic to update its database ("listen to yourself"), also avoids the dual
write but gives up read-your-own-writes on the service's own data.

An outbox row is an explicit, versioned message, not a copy of a table row:
an event id (UUID, used for deduplication downstream), the aggregate type
(routes to a topic), the aggregate id (becomes the message key, so all events
for one aggregate land in one partition in order), the event type, the
payload, and creation metadata. Events for child entities carry the
aggregate root's type and id so they share its partition. The payload is part
of the service's public API and evolves with compatibility rules; a change to
an internal table should not change what consumers receive.

The relay is at-least-once by construction. It can publish and then crash
before recording progress, and the broker itself may redeliver. The outbox
guarantees nothing is lost and nothing is invented; it does not guarantee
exactly once. Every consumer must therefore deduplicate, typically by
recording the event id in its own database in the same transaction as the
effect (an inbox or processed-messages table) and skipping ids it has seen,
with retention of that table at least as long as the broker can redeliver.
Effects that cannot share the consumer's transaction (an email, a payment
API) need an idempotency key derived from the event id.

There are two ways to relay. Log-based change data capture (Debezium on the
Postgres WAL or MySQL binlog, DynamoDB Streams, MongoDB change streams) reads
the transaction log, sees changes only after commit and in commit order, adds
little load and gives sub-second lag. A common trick is to insert the outbox
row and delete it in the same transaction: the log still carries the insert,
the table stays empty, and no cleanup job is needed, provided the router
ignores the delete and emits no tombstones for it. The cost is operating the
connector, and a stalled connector holds its replication slot, so the
database retains WAL until disk fills unless retention is capped and lag is
alerted on.

A polling publisher queries the outbox table on an interval. It is simple and
portable, but the obvious query is wrong. Sequence and identity values are
allocated when a row is inserted, not when its transaction commits, so a
transaction that took id 41 can commit after one that took id 42. A poller
that reads up to 42 and checkpoints "last id = 42" permanently skips 41 when
it becomes visible; nothing errors, the event is simply gone. Sequences also
leave permanent gaps on rollback, so waiting for every gap to fill hangs. Safe
polling either marks each row as published (and selects unpublished rows,
accepting that ordering then needs a separate guarantee), or filters on a
commit-ordered horizon: in Postgres, store `pg_current_xact_id()` as `xid8`
on each row and only read rows whose transaction id is below
`pg_snapshot_xmin(pg_current_snapshot())`, checkpointing (transaction id,
position). A long-running transaction then stalls the relay instead of
causing silent loss, which is the right failure.

Ordering is per aggregate, not global, and is easy to break after the outbox.
Several relay workers taking rows with `FOR UPDATE SKIP LOCKED` publish two
events for the same order in parallel and can swap them. A failed row that is
retried later while its successors are published reorders that aggregate. A
broker producer with retries and several in-flight requests can reorder
within a partition unless idempotent production is enabled. Keep one active
relay per partition of aggregates (one leader, or workers sharded by a hash of
aggregate id), stop that aggregate's stream on a failing row rather than
skipping it, and key messages by aggregate id. When consumers only need the
latest state, coalescing rows per aggregate before publishing is legitimate,
but then intermediate payloads are not delivered and handlers must accept
that.

## Method

1. List every effect the operation triggers outside its own transaction:
   broker messages, HTTP calls, emails, cache or index updates, saga steps.
   For each, note what breaks if it is lost and what breaks if it happens for
   a rolled-back change. Effects whose loss and duplication are both harmless
   can stay best-effort; document that choice.
2. Find the current dual writes: broker or HTTP calls inside transactions,
   publishes after `commit()`, `on_commit`/`after_commit` hooks, ORM signals
   and lifecycle callbacks, and bulk or raw SQL paths that bypass the code
   that would emit events.
3. Define the outbox row as a versioned message (event id, aggregate type,
   aggregate id, event type, payload, created time, and for polling a
   commit-ordering column). Emit it through one helper or repository method
   that requires an open transaction and fails otherwise, so a write outside
   the business transaction is impossible rather than discouraged. Route bulk
   operations through the same helper.
4. Choose the relay. Prefer log-based CDC when the database exposes its log
   and the team can operate a connector; choose a polling publisher for small
   volumes or where CDC is unavailable. For polling, use a commit-safe
   horizon or per-row published markers, never "id greater than last seen"
   alone. See the reference for both query shapes.
5. Fix ordering explicitly: message key equals aggregate id, one active
   publisher per aggregate partition, no skipping a failing row within an
   aggregate, idempotent producer settings on the broker client. Write down
   which ordering consumers may rely on.
6. Make every consumer idempotent: record the event id with the effect in one
   transaction, skip seen ids, pass the event id as the idempotency key to
   external APIs, and keep dedup records at least as long as redelivery is
   possible. Route poison messages to a dead-letter destination after a
   bounded number of attempts, with the event id, so they can be replayed.
7. Plan the outbox's life: delete or archive published rows (or use the
   insert-then-delete trick with CDC), cap WAL retention for replication
   slots, and expose relay lag, oldest unpublished age, backlog size,
   dead-letter count and connector or slot status as metrics with alerts.
8. Migrate safely: deploy the outbox write next to the old direct publish,
   compare, then switch publishing to the relay and remove the direct call.
   Backfill events for existing rows only if consumers need them, with
   deterministic event ids so a rerun deduplicates.
9. Test the bad schedules in isolation: kill the process between commit and
   publish and show the event still arrives; roll back after emitting and show
   nothing is published; kill the relay after publishing but before
   checkpointing and show the consumer sees a duplicate and ignores it; run
   two transactions that commit out of id order and show the poller publishes
   both; stop the broker or connector, write, restart, and show the backlog
   drains in per-aggregate order.

## Boundaries and failure modes

Common failures are publishing inside the transaction and producing ghost
events on rollback; publishing after commit or in an `on_commit` hook and
losing events on crash; outbox writes done in a separate transaction or
session, which recreates the dual write; ORM bulk updates or raw SQL that
skip the event helper; polling by "id greater than last seen", which silently
drops events from transactions that commit out of order; waiting for sequence
gaps to fill and stalling forever; parallel relay workers with `SKIP LOCKED`
that reorder an aggregate's events; skipping a failing row and publishing its
successors; keying messages by event id instead of aggregate id; assuming the
outbox gives exactly-once and leaving consumers non-idempotent; dedup tables
purged before redelivery is impossible; an unmonitored CDC connector whose
replication slot fills the disk; emitting delete tombstones for the outbox
cleanup; exposing internal table shapes as event payloads; and an outbox
table that grows without cleanup until the relay query slows. Treat the
design as unproven until the crash tests in step 9 pass.

Making a single repeated request safe with idempotency keys belongs to the
idempotency keys skill, which consumers here rely on. Retry budgets and
backoff for the relay and consumers belong to the backoff and timeout skill.
Guarding a non-transactional effect with a lock and fencing tokens belongs
to the distributed-locks skill. Changing outbox or event schemas on a live
system belongs to the live-schema-migration skill. Designing saga
compensation logic, choosing a broker, and building an event-sourced store
are out of scope; this skill covers getting each committed change announced
exactly once in effect.

Completion means every external effect of the operation is listed and
classified; each required one is written to the outbox in the business
transaction through a helper that cannot run outside it; the relay reads only
committed rows without gap loss, preserves per-aggregate order and records
progress; consumers deduplicate by event id; cleanup, lag and backlog
monitoring exist; and the crash tests show no lost, invented or reordered
events.
