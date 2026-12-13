---
name: design-distributed-locks
description: "Decide whether more than one process may touch a resource and, if a lock is needed, make it safe: classify it as efficiency or correctness, enforce correctness with fencing tokens or conditional writes at the protected resource, and choose acquire, renew and release protocols and lease lengths that survive pauses, failover and lost connections. Use for cluster-wide cron jobs, worker claims, read-modify-write on shared storage, or reviews of Redis SET NX PX, Redlock, Postgres advisory locks, etcd, ZooKeeper, DynamoDB or Kubernetes Lease locks. Gives the traps models usually miss: release by compare-and-delete, Redlock without fencing, session advisory locks behind PgBouncer transaction pooling, GC pauses outliving the lease, and preferring a conditional write over any lock."
metadata:
  version: "1.0.1"
  tags: "distributed-lock, distributed-locking, lease, lease-expiry, ttl-lock, fencing-token, fencing, epoch, sequencer, generation-number, stale-writer, zombie-writer, split-brain, two-writers, gc-pause, process-pause, redlock, redis-lock, set-nx, setnx, owner-token, compare-and-delete, lock-release, lock-renewal, watchdog, heartbeat-lease, etcd-lock, zookeeper-lock, curator, advisory-lock, pg-advisory-lock, select-for-update, conditional-write, compare-and-swap, cas, optimistic-concurrency, version-check, lock-delay, cron-runs-twice, singleton-job, duplicate-worker, mutual-exclusion, fencing-token, redlock, advisory-lock, pgbouncer, etcd-lease, kubernetes-lease, conditional-write"
  requires: "code-reading, test-execution"
  example-task: "Our nightly billing job takes a Redis SET NX lock with a 30 s TTL, but last month two workers both charged the same customers after one of them stalled; make the job safe to run on several nodes."
  resources: "references/fencing-protocols.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (Kleppmann fencing analysis, lease protocols); Redis, Postgres and PgBouncer behaviour from general knowledge, not re-read in this pass"
  not-checked: "current Redis and etcd client library helpers"
---

# Design distributed locks

Inputs: the invariant, every effect performed while holding the lock
(writes, messages, payments, external calls), the lock store and its
failover model, critical-section duration distribution, and runtime pause
behaviour (GC, VM migration, CPU throttling). Output: lock or no lock, its
class, the fencing or conditional-write scheme, the protocol, lease length,
behaviour when the store is unreachable, and tests.

## Decision rules

- First try to remove the lock: a conditional write at the resource (`UPDATE ... WHERE id=? AND version=?`, unique constraint, `INSERT ... ON CONFLICT DO NOTHING` as a claim, `SELECT ... FOR UPDATE SKIP LOCKED` for work queues) is atomic where the data lives.
- Efficiency lock (duplicate work is only waste): a single Redis `SET key token NX PX ttl` is fine. Correctness lock (duplicates cause harm): every protected write must check a fencing token, because a paused holder wakes up after its lease expired and still writes.
- Fencing: take a monotonically increasing token with the lock (etcd revision, ZooKeeper zxid or sequence node, a database sequence) and have the resource reject writes with a token lower than the highest seen. Redlock gives no fencing token; do not use it for correctness.
- Release only your own lock: compare token and delete atomically (Lua: `if redis.call("get",KEYS[1])==ARGV[1] then return redis.call("del",KEYS[1]) else return 0 end`); a plain `DEL` removes someone else's lock after your lease expired.
- Lease length: above the p99.9 critical section plus renewal margin; renew at about one third of the TTL; if renewal fails, stop work before the lease ends. A long lease does not fix pauses, fencing does.
- Postgres advisory locks: session-level `pg_advisory_lock` breaks behind PgBouncer transaction pooling (the lock stays on a server connection another client gets) and leaks if not released; prefer `pg_advisory_xact_lock` inside one transaction.
- Kubernetes: use a Lease object via client-go leader election for singletons; it is still a lease, so side effects need fencing or idempotency.
- Lock store unreachable: fail closed for correctness locks (do not run), fail open only for efficiency locks, and say so in code.
- External effects that cannot check a token (payment APIs, emails): protect with idempotency keys at the provider instead of trusting the lock.

## Method

1. Write the invariant and the effects; try to replace the lock with a conditional write.
2. Classify efficiency versus correctness.
3. For correctness, design fencing at each resource using [fencing protocols](references/fencing-protocols.md).
4. Specify acquire, renew, release and the unreachable-store behaviour.
5. Test: pause the holder past its lease (SIGSTOP or a debugger), fail over the store, drop the connection mid-section; no protected write from a stale holder succeeds.

Background on lock stores and analyses: [background](references/background.md).

## Boundaries

Leader election: leader election skill. Database row races: database race
conditions skill. Idempotent external calls: idempotency keys skill. Done
when stale holders cannot write and the pause and failover tests pass.
