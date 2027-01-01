---
name: design-read-after-write-consistency
description: "Give a client session read-your-writes and related session guarantees over asynchronous replicas and caches: map which reads need Terry's Read-Your-Writes, Monotonic Reads, Writes-Follow-Reads or Monotonic Writes; carry a causal token (LSN, GTID, Cosmos session token, version); choose sticky-primary windows, WAIT FOR / WAIT_FOR_EXECUTED_GTID_SET, DynamoDB ConsistentRead, Aurora aurora_replica_read_consistency, or Cosmos Session; avoid cache-then-replica re-poisoning; treat async failover RPO>0 as acknowledged-write loss; fall back to primary on wait timeout. Python lab 25/25."
metadata:
  version: "1.0.3"
  tags: "read-after-write, read-your-writes, ryw, replica-lag, replication-lag, session-guarantees, session-consistency, monotonic-reads, monotonic-writes, writes-follow-reads, causal-consistency, causal-token, consistency-token, lsn, gtid, pg_current_wal_lsn, pg_last_wal_replay_lsn, wait-for-lsn, WAIT_FOR_EXECUTED_GTID_SET, sticky-primary, sticky-session, read-from-primary, aurora-replica-lag, aurora_replica_read_consistency, dynamodb-consistent-read, ConsistentRead, cosmos-session, session-token, bounded-staleness, consistent-prefix, eventual-consistency, async-replication, failover-rpo, acknowledged-write-loss, cache-aside-replica, version-vector"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "After a user saves their profile we route the next GET to a read replica and they still see the old name for a few seconds; under load some users also see a newer feed then an older one when the proxy round-robins replicas. Design session routing so each user always reads their own writes, successive reads never go backwards, waits have a timeout that falls back to the primary, and a lagging replica cannot refill the cache with a stale row after invalidation."
  resources: "references/read-after-write-tables.md"
---

# Design read-after-write consistency

Use when writes go to a primary (or writer) and subsequent reads may hit
asynchronous replicas, secondary regions, a look-aside cache filled from a
replica, a GSI/materialized view, or a connection pooler that load-balances
reads — and clients observe missing own writes, going backwards in time across
requests, or "I saved it but the next page is empty". Also use when reviewing
PostgreSQL hot-standby / `WAIT FOR` LSN flows, MySQL GTID waits, Aurora reader
endpoints and `aurora_replica_read_consistency`, DynamoDB
`ConsistentRead` / global tables, Cosmos DB session tokens, or sticky-primary
middleware. Inputs are which operations need which session guarantee, how
replicas and caches are selected today, acceptable extra latency vs staleness,
failover durability (sync vs async), and how session identity is carried
(cookie, token, connection). Produce: the guarantee set per path, the token or
routing mechanism, wait/timeout/fallback policy, cache-fill rules after writes,
and tests for lag, replica hopping, wait timeout, cache re-poison, and async
failover loss.

**Cross-skill ownership.** Deleting or versioning look-aside cache entries,
stampede control, and leases belong to `design-cache-invalidation`; this skill
owns the *replica / session* side of "do not refill from a lagging replica after
my write" and the session guarantees themselves. Capturing commits into a log or
outbox for downstream consumers is `design-change-data-capture` /
`design-transactional-outbox` — those ship change *events*, not per-session read
routing. Leader/primary election and fencing are `design-leader-election` /
`design-distributed-locks`. Idempotent retries of the write itself are
`design-idempotency-keys`. This skill does not replace choosing a globally
linearizable store; it layers session guarantees on weakly consistent replicas.

## Knowledge that changes decisions

- **Four session guarantees (Terry et al., PDIS 1994) are the vocabulary.**
  *Read-Your-Writes (RYW):* a session's reads see its own earlier writes.
  *Monotonic Reads:* successive reads never see a write set that shrinks
  (no "newer then older"). *Writes-Follow-Reads:* a write is ordered after the
  writes that prior reads in the session observed. *Monotonic Writes:* a
  session's writes are applied in the order it issued them. They are
  independent per session; requesting them restricts which replicas may serve
  the next op, trading availability for consistency. Lab: lagging replica breaks
  RYW; hopping a slow replica after a fast one breaks monotonic reads.

- **Async replicas make RYW a routing problem, not a SQL problem.** A commit on
  the primary returns before (or without waiting for) apply on standbys. An
  immediate `SELECT` on a reader can miss the row. Fixes are: (1) sticky-primary
  for a window after writes, (2) wait until the reader's apply position reaches
  the write's position, (3) carry a version and refuse older replicas, or (4)
  use a store API that offers session/strong reads. Lab: sticky and token
  policies return the new value while `policy=none` returns `None`.

- **Causal tokens are the portable mechanism.** After a write, record a position:
  PostgreSQL WAL LSN (`pg_current_wal_insert_lsn` / commit LSN), MySQL GTID from
  the OK packet (`SESSION_TRACK_GTIDS`), a row version / change number, or a
  Cosmos session token. On the next read, either wait until
  `pg_last_wal_replay_lsn() >= token` (PostgreSQL 19 `WAIT FOR LSN … MODE
  standby_replay`), `WAIT_FOR_EXECUTED_GTID_SET(gtid, timeout)` on MySQL, or
  route to a replica already at that position / to the primary. Only
  `standby_replay` (not merely write/flush) guarantees visibility for queries.
  Lab: wait catches the replica up; token refuses a stale replica and falls back
  to primary.

- **Waits need budgets and a fallback.** A hung or forever-lagging replica turns
  RYW into an outage if the client waits unboundedly. Cap the wait; on timeout
  read the primary (or fail explicitly). Aurora's
  `aurora_replica_read_consistency` = `SESSION` waits for that session's
  forwarded writes; `GLOBAL` waits for all committed data as of query start;
  `EVENTUAL` does not wait. Cosmos *Session* is the default and gives RYW +
  monotonic reads within a session when the token is presented; *Strong* /
  *Bounded staleness* cost more read quorum. DynamoDB table/LSI
  `ConsistentRead=true` is per-request strong; GSIs and streams stay eventual.

- **Sticky-primary is simple and load-sensitive.** Pin the session to the writer
  for N seconds or until the replica's reported lag is below a threshold. It
  preserves RYW without LSN plumbing but concentrates read load on the primary
  after write-heavy moments and does nothing for monotonic reads across
  replicas once the window ends while lag remains (lab: expired sticky + lag →
  stale). Combine with a token after the window, or extend sticky while
  `replica_lsn < session_write_lsn`.

- **Cache-then-replica re-poisons after a correct invalidate.** Write primary →
  delete cache key → miss → fill from a lagging replica → cache holds the old
  value again until TTL. Facebook-style markers (or "min version") force misses
  for recently written keys to the primary until replicas catch up. This is the
  junction with `design-cache-invalidation`; the failure mode is replica lag,
  not the delete itself. Lab: invalidate + replica fill restores 10 after write
  of 12; marker fill returns 12.

- **Acknowledged async writes can vanish on failover (RPO > 0).** If the primary
  ACKs a commit before WAL is on a promotable standby, failover can promote a
  standby that never saw that commit — the client "successfully" wrote data that
  no longer exists. Synchronous commit / `remote_write` / `remote_apply`, or a
  Multi-AZ quorum that requires standby durability before ACK, closes that hole
  at the cost of latency. Lab: `durable_on_standby=False` then failover restores
  the previous value.

- **Connection poolers and multi-tab clients drop session state.** RYW tokens
  must travel with the *logical* session (cookie, gateway header, SDK session),
  not only one TCP connection. Merging tabs means taking the component-wise max
  of tokens (lab). Round-robin across replicas without a token is a monotonic-
  reads bug even when each replica is internally consistent.

- **Measured lab (Python, the author's own, files not included): 25/25** — RYW
  miss under lag, sticky primary, LSN wait + timeout fallback, causal token,
  monotonic-read hop, cache re-poison + marker, async failover loss,
  Cosmos-style shared token, Dynamo eventual vs strong, lag arithmetic, sticky
  expiry, GSI staleness, pin vs round-robin.

## Method

1. List read paths after writes (same request, next page, other device, cache,
   search index, analytics replica). Mark each with the needed guarantees
   (usually RYW for "echo my edit"; monotonic reads for feeds and wizards).
2. Measure replica lag under peak write load (LSN/GTID lag, Aurora
   `ReplicaLag`, p99). Size sticky windows and wait timeouts from that, not
   from idle lag.
3. Pick a token: LSN, GTID, row version, or vendor session token. Persist it on
   the client or edge for the session; never assume the pooler sticks forever.
4. Choose enforcement per path: sticky-primary (cheap, load risk), wait-on-
   replica (scales reads, needs timeout), strong/session API flag (Dynamo/
   Cosmos/Aurora), or primary-only for correctness-critical reads (balances,
   authz).
5. Implement wait with an explicit budget and fallback to primary or error; log
   wait time and timeout rate.
6. After cache invalidation on write, mark keys so misses fill from the primary
   (or wait) until replicas pass the write version — do not fill from any
   replica by default in that window.
7. State failover durability: async ACK ⇒ document RPO and client retry/reconcile
   after failover; sync or quorum ACK when loss of an acknowledged write is
   unacceptable.
8. For multi-replica proxies, either pin a session to one replica (monotonic
   within that replica) or enforce tokens on every hop; do not round-robin
   bare.
9. Prove in tests: write then immediate replica read (must see write under the
   chosen policy); hop fast→slow replica (must not go backwards); wait timeout
   under injected lag; cache invalidate + lagging fill; kill primary with
   unreplicated ACK and assert loss or assert sync path retains the write.

Read [the tables](references/read-after-write-tables.md) when you choose a mechanism,
need the setting of a particular vendor, or write the lag and failover tests.

## Boundaries and failure modes

Common failures: reading replicas with no session policy; sticky window shorter
than p99 lag; waiting forever on a broken replica; using `standby_write` /
flush waits when queries need apply; assuming DynamoDB GSI or streams honor
`ConsistentRead`; dropping Cosmos/MySQL session tokens across services; filling
caches from readers after delete; treating async Multi-AZ as RPO 0; fixing RYW
in one microservice while the BFF still round-robins; and conflating this skill
with CDC/outbox design. Treat the design as unproven until lag, hop, timeout,
cache-repoison and failover tests pass.

Completion means each post-write read path names its guarantees and mechanism;
tokens are defined and carried; waits have budgets and fallbacks; cache fills
respect write markers; failover RPO is explicit; and the lab-style schedules
pass.
