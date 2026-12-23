---
name: implement-optimistic-locking-with-version-columns-in-sql
description: "use this when preventing lost updates on concurrent read-modify-write workflows (such as editing a document, balance, or inventory item) using an integer `version` column and conditional `UPDATE ... WHERE version = ?` without holding long row locks. Not for high-contention hot-row counters requiring pessimistic locks."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, sql, concurrency, optimistic-locking, transactions"
  example-task: "Prevent lost updates in a REST API PATCH endpoint using a `version` column, `If-Match` ETag header (HTTP 412), and HTTP 409 conflict handling."
---
# Implement optimistic locking with version columns in SQL

## When to use / not
- Concurrent users or workers read a record, edit it over seconds or minutes, and save it back where conflicts are occasional rather than constant.
- Ultra-high-contention single rows (e.g., 500 concurrent updates/sec to one flash-sale counter), where pessimistic `SELECT ... FOR UPDATE` or atomic `UPDATE stock = stock - 1 WHERE stock >= 1` avoids retry storms.

## Steps
1. Add a non-null integer `version BIGINT NOT NULL DEFAULT 1` column to the mutable entity table (avoid relying solely on `updated_at` timestamps, which can collide within the same millisecond or skew across clocks).
2. Return the current `version` to callers on every read (for HTTP APIs, expose it in the response body and/or as an `ETag: "v42"` header).
3. On write, execute an atomic conditional update—for example in PostgreSQL: `UPDATE items SET payload = $1, version = version + 1 WHERE id = $2 AND version = $3 RETURNING version;` (in MySQL, omit `RETURNING` and inspect affected rows).
4. Check the affected row count (`rows_affected == 1`): if `0`, distinguish 'record not found' (`404`) from a failed `If-Match` precondition (`412 Precondition Failed`) vs. an application-level version conflict (`409 Conflict`).
5. For automated background workers, retry a bounded number of times (e.g., 3–5 attempts with jittered backoff) by re-reading the fresh row and re-applying domain logic—NEVER retry blindly with the old stale payload.
6. Return `412 Precondition Failed` when `If-Match` fails (or `409 Conflict` for body-level version mismatches) along with the latest server version, and verify with a two-connection concurrency test that checks both the DB row and HTTP status code.

## Pitfalls
- Using `updated_at` timestamps instead of a monotonically increasing integer `version`—two writes in the same clock tick silently overwrite each other.
- Forgetting to check `rows_affected == 0` after the `UPDATE` and reporting `200 OK` when nothing was actually written.
- Retrying an optimistic lock failure without re-reading the latest row state first.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
