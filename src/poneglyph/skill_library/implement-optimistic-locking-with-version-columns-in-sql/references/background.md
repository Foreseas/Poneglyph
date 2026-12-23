# Implement optimistic locking with version columns in SQL: background

## Notes
Optimistic concurrency control works across PostgreSQL, MySQL, and SQLite (noting syntax differences such as MySQL lacking PostgreSQL's `UPDATE ... RETURNING`), and pairs naturally with HTTP `ETag` + `If-Match` (RFC 9110, returning 412 on mismatch) for stateless REST APIs.

## Result format
Schema `version` column, atomic `WHERE id = ? AND version = ?` SQL statement, `rows_affected` conflict check returning 409/412, and a concurrency unit test proving no lost update.

## Failure cases
- High conflict rate (>10–20% retries) on a hot row—switch to atomic delta updates (`SET balance = balance + $1`) or short `SELECT ... FOR UPDATE` transactions.
- ORM silently omits `version` on bulk `UPDATE` queries—enforce version checks in a single repository/service method or via database trigger.
- Two parallel requests collide in tests—write a deterministic two-connection integration test that reads `v=1` in both and asserts the second write fails with conflict.

## Sources (checked 2026-12-23)
- PostgreSQL Documentation Concurrency Control (MVCC): https://www.postgresql.org/docs/current/mvcc.html
- IETF RFC 9110 HTTP Conditional Requests (ETag and If-Match): https://datatracker.ietf.org/doc/html/rfc9110#name-if-match
- Martin Fowler Patterns of Enterprise Application Architecture (Optimistic Offline Lock): https://martinfowler.com/eaaCatalog/optimisticOfflineLock.html
