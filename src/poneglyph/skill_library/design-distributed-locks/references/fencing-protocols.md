# Fencing protocols for distributed locks

Schedules list steps in real-time order. L is the lock service, A and B are
clients, S is the protected resource. Every schedule can be forced in a test
by pausing a client at the marked step (breakpoint, latch, injected sleep,
`kill -STOP`), or by delaying its request with a proxy.

## 1. Paused holder, no fencing

1. A acquires the lease (TTL 30 s) from L.
2. A reads the record from S.
3. A pauses for 40 s.   <- pause here (GC, VM migration, SIGSTOP)
4. Lease expires at L. B acquires it.
5. B reads, modifies and writes S.
6. A resumes and writes its stale version to S.

Result: B's update is lost; both clients logged success. An expiry check
before step 6 does not help, because the pause can fall right after the check.

## 2. Delayed request, no pause

1. A acquires the lease and sends its write to S.
2. The network holds the write for longer than the TTL.   <- delay here
3. B acquires the lease and writes S.
4. A's old write reaches S and overwrites B.

Result: the same lost update with a perfectly healthy process. Only S can see
that the write is stale.

## 3. Fencing with a token, but no install step

1. A acquires with token 33 and pauses before writing.
2. Lease expires. B acquires with token 34 and starts slow preparatory work.
3. A resumes and writes with 33. S has never seen 34, so it accepts 33.
4. B writes with 34 and S accepts it.

Result: A's stale write was accepted while B already held the lock. Fix: B
installs 34 at S (step 2) before any other work, so 33 is refused at step 3.

## 4. Unsafe release

1. A acquires `lock:job` with owner value `a1`.
2. A pauses past the TTL. B acquires `lock:job` with owner value `b7`.
3. A resumes, finishes and runs `DEL lock:job`.
4. C acquires `lock:job` while B is still working.

Result: B and C run together. Fix: release only if the stored owner equals
`a1`, in one atomic step (a server-side script or the store's conditional
delete). Apply the same check to renewal, or A's `EXPIRE` extends B's lease.

## 5. Failover loses the lock

1. A acquires a lease on a single primary with asynchronous replication.
2. The primary crashes before replicating the key; the replica is promoted.
3. B acquires the same lease on the new primary.

Result: two holders with no pause at all. Acceptable for an efficiency lock,
fatal for a correctness lock without fencing at S.

## Token sources

| Store | Monotonic token | Notes |
| --- | --- | --- |
| etcd | create revision of the holder's lock key, or any `mod_revision` from the grant | Global revision is linearizable; compare it in `Txn` when S is etcd itself. |
| ZooKeeper | `czxid` of the lock znode, or the sequential node number in the Curator lock recipe | Must come from the same ensemble; do not mint a new session silently after expiry. |
| Relational database | a sequence or an `UPDATE ... RETURNING fence + 1` on a locks row | Only if the database is the single source of truth for grants. |
| Replicated log or cluster | leader epoch or term | Kafka leader epochs, Raft terms; every replica rejects older epochs. |
| Not valid | random owner values, wall-clock timestamps, counters on a node that can fail over, Redlock values | They can repeat or go backwards. |

## Resource-side checks

Install the token before the first effect (relational example):

```sql
UPDATE resources SET fence = :token
 WHERE id = :id AND fence < :token;      -- 1 row: installed, 0 rows: stale
```

Condition every later effect on the token still being current:

```sql
UPDATE resources SET balance = :new, updated_at = now()
 WHERE id = :id AND fence = :token;      -- 0 rows: lock lost, stop
```

When the lock store is the data store, the conditional write replaces the
lock entirely: compare revision and lease ID in an etcd `Txn`, use
`WHERE version = :seen` optimistic updates, compare-and-swap in a key-value
store, or `If-Match: <etag>` on object storage that supports conditional
writes. A replicated resource must reject the old token on every replica it
serves writes from; install the epoch on all of them, or let the coordination
service order replica-group reconfiguration.

A rejection is a signal, not an error to retry: the client lost the lock.
Abort, release nothing (the lock is no longer yours), and re-acquire only if
the work is still needed.

## Unfenceable effects

Third-party HTTP APIs, payment providers, email and SMS gateways and webhooks
usually cannot check a token. Options in order of preference:

1. Send an idempotency key the receiver deduplicates on, derived from the
   operation (for example `charge:{invoice_id}`), not from the lock grant.
2. Write the intent into a fenced table inside the lock, and let one sender
   deliver from that table with idempotency keys.
3. Partition the work so exactly one owner per key exists by routing rather
   than locking, and fence the partition assignment with its epoch.
4. Accept duplicates explicitly, with a reconciliation job, and write that
   decision down.

## Lease budget

Measure on a monotonic clock from the moment the acquire or renew request
was sent, not from when the reply arrived:

```
remaining = TTL - (now_monotonic - t_sent) - drift_margin
```

Stop admitting new work when `remaining` drops below the time the next step
needs, and never treat a late successful reply as a fresh full TTL. Choose
the TTL as a liveness trade-off: long enough that measured critical sections
plus their observed pauses rarely exceed it, short enough that the recovery
delay after a crashed holder is tolerable. No percentile bounds a future
pause; fencing, not the TTL, keeps the result correct. Renew at about a third
of the TTL if renewal is used, and stop mutating at once if a renewal fails or
times out.

## Stalled-holder test

1. Start the protected resource and lock store in an isolated environment.
2. Client A acquires and installs its token, then blocks on a latch before
   its write.
3. Advance or wait past the lease; client B acquires, installs its token and
   writes.
4. Release A's latch.
5. Assert: A's write is rejected, the resource holds B's value, A logs lock
   loss and does not retry, and no external effect was performed twice.
6. Repeat with a release-after-expiry schedule and with a lock-store
   failover between steps 2 and 3.
