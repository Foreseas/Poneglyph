# Background, measurements and failure modes

Use when application code reads shared database state, decides something,
and then writes: redeeming a limited coupon or invite, spending a balance
or credit, reserving stock, seats or time slots, enforcing "at most N" or
"at least one" rules, assigning unique handles or sequence numbers,
updating a profile or document that two people edit, or moving an object
through states (pending, paid, shipped). Also use when such data turns up
impossible in production (negative balance, duplicate redemptions,
overlapping bookings, an edit that silently vanished), when a security
report mentions race conditions, limit overrun or TOCTOU, or when choosing
or changing an isolation level. Inputs are the invariant at risk, the
statements of each code path in order, where the transaction starts and
ends, the database, version and configured isolation level, the ORM's save
behaviour, and which rows or ranges the decision depends on. Produce a
per-path verdict (anomaly class, mechanism, why it closes the gap), the
code and schema change, error handling and retry, and a concurrency test
per invariant.

## Knowledge that changes decisions

Requests are not atomic, and low traffic hides it. Two requests that both
run the check before either runs the write both pass. Warszawski and Bailis
(ACIDRain, SIGMOD 2017) audited 12 self-hosted eCommerce platforms and
verified 22 attacks (nine inventory, eight voucher, five cart); all 22
worked under default isolation, and 17 came from wrong transaction scope,
so they also worked at the strongest level the databases offered. The
Flexcoin Bitcoin exchange shut down in March 2014 after thousands of
simultaneous transfer requests overdrew accounts before balances updated.
Kettle's single-packet attack (PortSwigger, 2023) lands 20 to 30 HTTP/2
requests within about 1 ms (median spread 1 ms against 4 ms for last-byte
sync, Melbourne to Dublin), so attackers get local-network timing from
anywhere; "the window is only a millisecond" is not a defence.

The default levels allow the common anomalies. Measured on PostgreSQL 17.11
with 20 threads released by a barrier: a coupon checked with `SELECT count`
and then inserted under READ COMMITTED was redeemed more than once in 7 of
10 trials (up to 8 times); 20 threads doing 50 read-then-write increments
ended at 74 instead of 1,000. A balance checked in application code and
then decremented with an atomic `balance = balance - 100` still went to
-300 from 500: an atomic write after a separate check is still a race.

Know what each level and engine actually prevents (Hermitage test suite,
Kleppmann; PostgreSQL manual section 13.2; Berenson et al. 1995):

- READ COMMITTED (default in PostgreSQL, Oracle, SQL Server) prevents
  dirty reads and dirty writes, nothing more. Lost update, write skew and phantoms happen. PostgreSQL
  re-checks the `WHERE` clause of an `UPDATE`, `DELETE` or `SELECT ... FOR
  UPDATE` against the newest committed row after waiting for its lock,
  which is why a single conditional statement is safe here.
- PostgreSQL REPEATABLE READ is snapshot isolation: it aborts a transaction
  that updates a row changed since its snapshot (SQLSTATE 40001), so lost
  updates become errors and phantom reads cannot occur, but write skew still commits, including predicate write skew (an overlap check before an insert). Measured:
  the textbook two-doctors-on-call write skew left nobody on call in 14 of
  20 trials; check-then-insert double-booked a room in 20 of 20.
- MySQL/InnoDB REPEATABLE READ (its default) does not prevent lost update
  per Hermitage, because locking reads and writes see the latest committed
  row rather than the snapshot. MariaDB added `innodb_snapshot_isolation`
  (on by default from 11.6.2, so in the 11.8 LTS) that raises ER_CHECKREAD
  (1020) instead; MDEV-39263 still reported lost updates at about 1 in
  150,000 commits under contention with it on. Check the exact version.
- Oracle "serializable" is snapshot isolation and allows write skew. SQL
  Server's locking REPEATABLE READ blocks lost update and write skew on
  existing rows but not phantoms; its SNAPSHOT level allows write skew.
- SERIALIZABLE (PostgreSQL SSI, CockroachDB default, SQL Server locking)
  prevents all of these, but only for transactions that run at that level,
  and the application must retry the whole transaction on 40001 for the work to complete (the aborts, not the retries, give correctness).

Locks only lock rows that exist. `SELECT ... FOR UPDATE` fixed write skew
over existing rows (0 of 20 trials left nobody on call) but did nothing for
an empty result: check-for-overlap then insert still double-booked 20 of 20
under REPEATABLE READ with `FOR UPDATE`. Absence needs something to
collide on: a unique, partial unique or exclusion constraint, a row that
represents the resource (materialized conflict), an advisory lock keyed on
the resource (0 of 20 double-booked), or SERIALIZABLE predicate locks.

Constraints are the strongest guard because they hold for every code path,
including scripts and future endpoints, but they have their own error
modes. With a GiST exclusion constraint on (room, time range), 20 racing
pairs produced 18 exclusion violations (23P01) and 2 deadlock errors
(40P01) raised while checking the constraint; no double booking, but code
that only catches 23P01 returns 500 on the others.

SERIALIZABLE is cheap in code and expensive under contention. 20 threads
doing 1,000 increments under REPEATABLE READ with retry reached exactly
1,000 but needed 8,634 serialization failures; without retry 892 of 1,000
increments were silently dropped as errors. After 40001 every further
statement fails with 25P02 (transaction aborted), so retry means restarting
from `BEGIN` and re-reading, never repeating the last statement. PostgreSQL
SSI also takes relation-level predicate locks for sequential scans: two
transactions touching disjoint rows by an unindexed column failed in 30 of
30 trials and in 0 of 30 once the column had an index. Data read inside a
serializable transaction is not valid until commit succeeds.

Lock order decides deadlocks. Two transfers locking (A, B) and (B, A) with
`FOR UPDATE` deadlocked in 20 of 20 trials; sorting the ids first gave 0.
A published agent skill's transfer example locks source then destination,
which is exactly the unordered pattern.

ORMs and session stores widen the window. Loading a whole row and saving
every column back lost a concurrent edit to a different column (one request
changed email, the other name; the result kept the new email and the old
name). A version column checked in the `WHERE` clause turned that into a
detected conflict (row count 0 for the loser), which the code must surface
or retry rather than ignore. Kettle notes that sessions and caches cannot
protect database invariants, and that in-memory batching per request causes
exactly this overwrite.

A popular published rule is wrong in both directions: "lost update happens
at any isolation level without a version check or FOR UPDATE". PostgreSQL
REPEATABLE READ and SERIALIZABLE detect it (892 of 1,000 attempts aborted
in the test above), while MySQL REPEATABLE READ does not. State the engine.

## Method

1. Write the invariant per resource in one sentence ("a coupon is redeemed
   at most once", "balance never below zero", "a room has no overlapping
   bookings", "at least one doctor on call", "an edit is never silently
   discarded").
2. For each code path that can break it, list the statements in order and
   mark the transaction boundaries. Include ORM saves, callbacks, background
   jobs and admin scripts. If the check and the write are in different
   transactions or requests, it is a scope bug and no isolation level
   helps; fix the scope first.
3. Classify: read then write the same row (lost update); read a set or
   aggregate then write a different row (write skew); read for absence then
   insert (phantom); read several rows at different times (read skew); full
   object write-back over concurrent edits (ORM lost update).
4. Pick the narrowest mechanism that closes that class, preferring ones the
   database enforces for every path:
   - Single statement with the check in it: `UPDATE ... SET balance =
     balance - :x WHERE id = :id AND balance >= :x RETURNING ...`, `UPDATE
     coupons SET used = true WHERE code = :c AND NOT used RETURNING ...`,
     `INSERT ... ON CONFLICT`. Treat zero affected rows as "rule refused".
   - Constraint for uniqueness, at-most-one and non-overlap: unique, partial
     unique (`WHERE active`), exclusion (`EXCLUDE USING gist`), `CHECK
     (balance >= 0)` as a backstop.
   - Row lock when logic must run between read and write: `SELECT ... FOR
     UPDATE` on every row the decision depends on, in a fixed global order,
     in the same transaction as the write, with a lock timeout.
   - Version check when users edit for seconds or minutes (optimistic):
     `WHERE id = :id AND version = :v`, increment version, report or merge
     on zero rows; never hold a row lock across user think time.
   - Materialize the conflict when the rule is about absence or a set:
     lock a parent row (the room, the shift, the account) or take
     `pg_advisory_xact_lock(resource)` before checking.
   - SERIALIZABLE when invariants span many rows or paths are too many to
     audit, with a generic retry wrapper, indexes on the predicates, short
     transactions and `READ ONLY` where possible.
5. Handle the new errors explicitly: 40001 and 40P01 retry the whole
   transaction with jittered backoff and a small attempt cap; 23505 and
   23P01 map to a domain result such as "already redeemed" or "slot taken";
   lock timeouts map to a retryable 409 or 503. Never retry inside an
   aborted transaction.
6. Prove it with two tests per invariant, and say which one is which.
   Reproduction (deterministic): two connections, the invariant at its edge
   (stock = 1), and a synchronization point placed AFTER both workers have
   done their read and decision and BEFORE either writes; a barrier before
   the read, or a sleep between check and write, only makes the overlap
   likely, not certain. On the old code this fails every time. Stress
   (statistical): N = 20 workers released together by a barrier at the start,
   repeated 10 to 20 trials, against the fixed code; a barrier after the
   read cannot be used there, because a read that takes the lock (`FOR
   UPDATE`) blocks the second worker before it reaches the barrier, so use a
   barrier timeout and treat the lock wait as the expected outcome. Assert on
   stored state and on counts, with exact expectations: exactly one worker
   reports success, the other N-1 get the defined refusal (not an exception),
   stock is exactly 0 (not "at least 0"), exactly one order row exists. An
   assertion such as `stock >= 0` or `orders <= stock` also passes when every
   purchase fails; require the success count to equal the available stock and
   count unexpected errors as failures. Run the reproduction against the old
   code to see it fail and the stress test against the fix. For HTTP
   endpoints add a parallel-request test (separate sessions, since some
   frameworks serialize requests per session and hide the race).
7. Keep the fix when code changes: put the constraint in the migration,
   name the lock order in code, and keep the concurrency tests in CI against
   the real database engine, not SQLite or mocks.

Read [race tables](race-tables.md) for the anomaly-to-fix
matrix, engine behaviour per level, measured results, SQL recipes and a
barrier test harness.

## Boundaries and failure modes

Typical failures: a check in application code followed by an "atomic"
write; wrapping the code in a transaction at READ COMMITTED and calling it
fixed; `FOR UPDATE` on a query that can return no rows; locking rows in
request order; catching only one of 23505, 23P01, 40001 and 40P01; retrying
the failed statement instead of the transaction; turning on SERIALIZABLE
for some transactions while others writing the same data stay weaker;
SSI with sequential scans causing retry storms; trusting MySQL REPEATABLE
READ or Oracle "serializable" to stop lost updates or write skew; ORM saves
that write all columns; caches, sessions or in-process mutexes used to
guard database rows across several app servers; testing races with
sequential calls, one shared session, SQLite or mocks; asserting on HTTP
responses instead of the stored invariant; and one-off data fixes without
a constraint, so the bad rows return.

Retried requests and duplicate deliveries of the same operation belong to
the idempotency keys skill; locks and leases across services, and
fencing stale writers, to the distributed locks skill; multi-service
workflows to the saga skill; publishing events consistently with the write
to the transactional outbox skill; per-client request caps to the rate
limits skill; retry timing to the backoff and timeouts skill; adding
constraints to large live tables to the live schema migration skill;
diagnosis steps and a worked inventory schedule are in
[race diagnosis](race-diagnosis.md). Money rounding and amounts belong to the money skill.

Completion means every invariant is written down with all paths that can
break it; each path has a named anomaly class and a mechanism the database
enforces; transaction scope covers check and write; lock orders are fixed;
constraint, serialization, deadlock and timeout errors map to defined
outcomes; and a barrier-synchronized concurrency test per invariant fails
on the old code and passes on the new one in CI against the real engine.
