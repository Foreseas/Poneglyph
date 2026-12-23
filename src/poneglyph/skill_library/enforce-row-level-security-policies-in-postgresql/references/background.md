# Enforce Row-Level Security (RLS) in PostgreSQL: background

## Notes
Passing `true` as the second argument to `current_setting('app.tenant_id', true)` returns `NULL` instead of an error when unset, which fails closed cleanly when wrapped with `NULLIF(..., '')`.

## Result format
Database-enforced tenant isolation that fails closed even if application code omits a `WHERE` clause.

## Failure cases
- `invalid input syntax for type uuid`: ensure `NULLIF(current_setting('app.tenant_id', true), '')::uuid` is used so empty strings evaluate to `NULL`.
- Slow queries after enabling RLS: add `(tenant_id, ...)` indexes and verify `EXPLAIN ANALYZE` pushes the RLS predicate into an Index Scan.

## Sources (checked 2026-12-23)
- PostgreSQL Documentation: Row Security Policies (https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- PostgreSQL Documentation: `SET LOCAL` and `current_setting` (https://www.postgresql.org/docs/current/sql-set.html)
