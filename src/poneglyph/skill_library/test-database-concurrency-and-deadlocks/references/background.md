# Test database concurrency and deadlocks: background

## Notes
A 30-line barrier-synchronized 2-connection test catches race conditions before production that load tests often miss until peak traffic.

## Result format
Concurrency test pattern (2-connection barrier setup), lock-ordering/atomic-SQL fix, SQLSTATE retry loop and DB lock-monitoring settings.

## Failure cases
- `SELECT FOR UPDATE` blocks all workers on a job table: switch to `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1` so concurrent workers claim distinct rows without waiting.
- High contention on a single hot counter row causes lock timeouts: append delta rows and aggregate asynchronously, or shard the counter across N sub-rows.

## Sources (checked 2026-12-20)
- PostgreSQL Documentation, Concurrency Control & Explicit Locking (postgresql.org/docs/current/mvcc.html)
- Martin Kleppmann, Designing Data-Intensive Applications — Transactions & Isolation Anomalies
