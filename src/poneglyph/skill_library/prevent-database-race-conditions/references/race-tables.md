# Race tables

Reference for the database race conditions skill: anomaly classes and their
fixes, what each engine's levels prevent, measured results, SQL recipes and
a barrier test harness.

## Anomaly to fix matrix

| Class | Shape | Fix that closes it | Fixes that do not |
| --- | --- | --- | --- |
| Lost update | read row, compute, write same row | single `UPDATE ... SET x = x + :d`; `FOR UPDATE` before the read; version check; PG REPEATABLE READ or SERIALIZABLE with retry | wrapping in a READ COMMITTED transaction; MySQL REPEATABLE READ |
| Check then act on one row | read limit, then write | conditional `UPDATE ... WHERE <rule> RETURNING`; `FOR UPDATE`; `CHECK` constraint as backstop | separate check followed by atomic write |
| Write skew | read set or aggregate, write another row | `FOR UPDATE` on every row the decision reads; lock a parent row; SERIALIZABLE | snapshot isolation (PG REPEATABLE READ, Oracle serializable, SQL Server SNAPSHOT) |
| Phantom (absence) | check none exist, then insert | unique, partial unique or exclusion constraint; advisory lock on the resource key; lock a parent row; SERIALIZABLE | `FOR UPDATE` on the empty check; REPEATABLE READ |
| ORM lost update | load object, change one field, save all | update only changed columns; version column; `FOR UPDATE` | ORM transaction at default level |
| Scope bug | check and write in different transactions or requests | move both into one transaction or one statement; constraint | any isolation level |
| Deadlock | locks taken in input order | sort ids and lock in that order; lock timeout; retry on 40P01 | longer timeouts |

## What levels prevent (Hermitage summary, check versions)

| Engine and level | Lost update (P4) | Write skew on rows (G2-item) | Phantom write skew (G2) |
| --- | --- | --- | --- |
| PostgreSQL read committed (default) | no | no | no |
| PostgreSQL repeatable read (snapshot isolation) | yes, as 40001 | no | no |
| PostgreSQL serializable (SSI) | yes | yes | yes |
| MySQL/InnoDB repeatable read (default) | no | no | no |
| MySQL/InnoDB serializable | yes | yes | yes |
| MariaDB repeatable read with `innodb_snapshot_isolation=ON` | yes, as ER_CHECKREAD 1020 (bug MDEV-39263 under contention; fixed in 10.6.26, 10.11.17, 11.4.11, 11.8.7 and 12.3.2) | no | no |
| Oracle read committed (default) | no | no | no |
| Oracle serializable (snapshot isolation) | yes | no | some |
| SQL Server read committed (default, locking or RCSI) | no | no | no |
| SQL Server repeatable read | yes | yes | no |
| SQL Server snapshot | yes | no | no |
| SQL Server serializable | yes | yes | yes |
| CockroachDB serializable (default) | yes | yes | yes |

"yes" means the anomaly is prevented, either by blocking or by aborting
one transaction. Hermitage lists further anomalies (G-single read skew,
PMP, OTV); consult it and the engine manual for the exact version in use.

## Measured on PostgreSQL 17.11, psycopg 3.3.6

Each worker had its own connection; workers were released by a
`threading.Barrier`; a 0.5 to 10 ms sleep between check and write widened
the window as a slow request would.

| Scenario | Setup | Result |
| --- | --- | --- |
| Read-then-write counter, READ COMMITTED | 20 threads x 50 | 74 of 1,000 |
| `UPDATE SET v = v + 1`, READ COMMITTED | 20 x 50 | 1,000 |
| `SELECT ... FOR UPDATE` then write, READ COMMITTED | 20 x 50 | 1,000 |
| Read-then-write, REPEATABLE READ, no retry | 20 x 50 | 108; 892 attempts failed with 40001 |
| Read-then-write, REPEATABLE READ, retry whole transaction | 20 x 50 | 1,000; 8,634 serialization failures |
| Coupon: `SELECT count` then insert, READ COMMITTED | 20 threads, 10 trials | overrun in 7 trials, max 8 redemptions |
| Coupon: read `used` flag, then set it and insert | 20 x 10 | overrun in 8 trials, max 4 |
| Coupon: `UPDATE ... WHERE NOT used RETURNING` | 20 x 10 | exactly 1 every trial |
| Coupon: `FOR UPDATE` on coupon row | 20 x 10 | exactly 1 |
| Coupon: unique constraint on code | 20 x 10 | exactly 1 (others 23505) |
| Coupon: count-then-insert at SERIALIZABLE with retry | 20 x 10 | exactly 1 |
| Balance 500: `UPDATE ... WHERE bal >= 100 RETURNING` | 20 threads | 5 successes, final 0 |
| Balance 500: app check, then `bal = bal - 100` | 20 threads, two runs | 14 and 8 successes, final -900 and -300 |
| Two doctors on call, each goes off if count >= 2, READ COMMITTED | 2 threads, 20 trials | nobody on call in 20 |
| Same, REPEATABLE READ | 20 trials | nobody on call in 14 |
| Same, `FOR UPDATE` on the counted rows | 20 trials | 0 |
| Same, SERIALIZABLE | 20 trials | 0; one 40001 per trial |
| Room booking: check overlap, then insert, REPEATABLE READ | 2 threads, 20 trials | double-booked 20 |
| Same with `FOR UPDATE` on the (empty) check | 20 trials | double-booked 20 |
| Same, SERIALIZABLE | 20 trials | 0; one 40001 per trial |
| Same, `EXCLUDE USING gist (room WITH =, during WITH &&)` | 20 trials | 0; 18 x 23P01 and 2 x 40P01 deadlock while checking the constraint |
| Same, `pg_advisory_xact_lock(42, room)` before check | 20 trials | 0 |
| Transfers locking (A, B) and (B, A) with `FOR UPDATE` | 2 threads, 20 trials | 20 deadlocks (40P01) |
| Same, ids sorted before locking | 20 trials | 0 deadlocks |
| ORM-style full-row save, one edits email, one name | 2 threads | new email kept, name edit lost |
| Same with `WHERE version = :v`, version + 1 | 2 threads | row counts 1 and 0; loser detected |
| Statement after 40001 in same transaction | | fails with 25P02 (in failed transaction) |
| SERIALIZABLE, disjoint rows filtered by unindexed column | 2 threads, 30 trials, 2,000 rows | 40001 in 30 trials |
| Same with an index on the column | 30 trials | 0 |

## SQL recipes (PostgreSQL)

```sql
-- Spend with the rule inside the statement; zero rows means refused.
UPDATE wallets SET balance = balance - $1
WHERE id = $2 AND balance >= $1 AND $1 > 0  -- reject zero or negative debits
RETURNING balance;

-- One-time coupon.
UPDATE coupons SET redeemed_by = $1, redeemed_at = now()
WHERE code = $2 AND redeemed_by IS NULL
RETURNING code;

-- At most one active subscription per user.
CREATE UNIQUE INDEX one_active_sub ON subscriptions (user_id) WHERE active;

-- No overlapping bookings per room.
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE bookings ADD CONSTRAINT no_overlap
  EXCLUDE USING gist (room_id WITH =, during WITH &&);
-- room_id and during must be NOT NULL (a NULL comparison never conflicts) and CHECK (NOT isempty(during)).

-- Backstop.
ALTER TABLE wallets ADD CONSTRAINT balance_nonneg CHECK (balance >= 0);

-- Absence check without a constraint: serialize on the resource key.
-- Use READ COMMITTED for the check: at REPEATABLE READ the snapshot starts with
-- this very statement, so after waiting for the lock the check cannot see a booking committed meanwhile.
SELECT pg_advisory_xact_lock(hashtext('room'), $1);

-- Ordered row locks for multi-row logic.
SELECT * FROM accounts WHERE id = ANY($1) ORDER BY id FOR UPDATE;

-- Optimistic edit.
UPDATE documents SET body = $1, version = version + 1
WHERE id = $2 AND version = $3;

-- Bound waiting instead of piling up.
SET LOCAL lock_timeout = '2s';
```

MySQL/InnoDB: the single conditional UPDATE works (check the affected-row count; MySQL 8.4 has no `UPDATE ... RETURNING`), but it has no partial unique indexes or exclusion constraints: use a generated-column unique index, a parent row lock or `GET_LOCK`; in
REPEATABLE READ, `SELECT ... FOR UPDATE` and `UPDATE` read the latest
committed row, not the snapshot, and range locking reads take gap and
next-key locks, which also block inserts into the range and can deadlock.

## Error map

| SQLSTATE | Meaning | Handling |
| --- | --- | --- |
| 40001 | serialization failure | roll back, retry from `BEGIN`, re-read everything, capped attempts with jitter |
| 40P01 | deadlock detected | same as 40001; fix lock order if frequent |
| 23505 | unique violation | domain result such as "already redeemed" |
| 23P01 | exclusion violation | domain result such as "slot taken" |
| 55P03 | lock not available (lock timeout, NOWAIT) | retryable conflict response |
| 25P02 | statement inside aborted transaction | bug in retry logic: you retried a statement, not the transaction |

## Test harnesses (Python, psycopg; sketches, not run in this pass)

Reproduction: a barrier AFTER both reads, BEFORE either write, so the bad
interleaving happens every time on the unfixed code.

```python
import threading, psycopg

def reproduce(dsn):                       # stock = 1 seeded by setup()
    barrier = threading.Barrier(2, timeout=5)
    results = []
    def buy(i):
        with psycopg.connect(dsn) as conn:
            stock = conn.execute("select stock from items where id=1").fetchone()[0]
            if stock > 0:
                barrier.wait()            # both have read stock = 1, neither has written
                conn.execute("update items set stock = stock - 1 where id=1")
                conn.execute("insert into orders(item_id, buyer) values (1, %s)", (i,))
                results.append("ok")
            else:
                results.append("sold_out")
    ts = [threading.Thread(target=buy, args=(i,)) for i in range(2)]
    [t.start() for t in ts]; [t.join() for t in ts]
    return results                        # old code: ["ok", "ok"], stock -1, 2 orders
```

Stress against the fix: all workers start together, the purchase function
under test is called as is (no hook inside it), and the assertions are exact.

```python
def stress(n, dsn, purchase, trials=10):
    for _ in range(trials):
        setup(stock=1)                    # fresh state per trial
        barrier = threading.Barrier(n, timeout=10)
        out, errors = [], []
        def worker(i):
            try:
                with psycopg.connect(dsn) as conn:
                    barrier.wait()
                    out.append(purchase(conn, i))   # returns "ok" or "sold_out"
            except Exception as e:                  # lock timeout, 40001 after retries, bugs
                errors.append(e)
        ts = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
        [t.start() for t in ts]; [t.join() for t in ts]
        assert not errors, errors                   # a failing purchase is a failure
        assert out.count("ok") == 1                 # exactly one success, not <= 1
        assert out.count("sold_out") == n - 1
        assert stock() == 0 and order_count() == 1  # exact, so all-fail cannot pass
```

Confirm the reproduction fails on the old code and the stress test passes
on the fix; also make the stress test fail on a deliberately broken fix (an
unconditional decrement) to prove the assertions can fail.

## Sources

- Warszawski, Bailis, "ACIDRain: Concurrency-Related Attacks on
  Database-Backed Web Applications", SIGMOD 2017 (22 attacks in 12 apps;
  5 level-based, 17 scope-based; Flexcoin 2014).
- James Kettle, "Smashing the state machine: the true potential of web
  race conditions", PortSwigger Research, 2023 (single-packet attack,
  sub-states, Devise/GitLab CVE-2022-4037, defences).
- Martin Kleppmann, Hermitage test suite (github.com/ept/hermitage),
  per-engine isolation results.
- PostgreSQL 18 manual §13.2 Transaction Isolation (WHERE re-check in
  READ COMMITTED, 40001 retry, SSI predicate locks, sequential-scan note).
- Berenson et al., "A Critique of ANSI SQL Isolation Levels", 1995.
- MariaDB 11.8 release notes (MDEV-35124), MariaDB isolation testing blog,
  MDEV-39263.
- Counterexamples: bookforge-ai transaction-isolation-level-auditor
  SKILL.md (lost update claimed at any level), majiayu000
  database-locking SKILL.md (unordered transfer locks).
