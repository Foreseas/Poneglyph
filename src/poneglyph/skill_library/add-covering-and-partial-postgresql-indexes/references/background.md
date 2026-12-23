# Add covering and partial PostgreSQL indexes: background

## Notes
`INCLUDE` columns are stored only in B-tree leaf pages (not internal branch pages), allowing non-B-tree-sortable types and smaller tree height than putting every column in the index key.

## Result format
Smaller, write-safe PostgreSQL partial and covering indexes verified via `EXPLAIN (ANALYZE, BUFFERS)` with Index-Only Scans.

## Failure cases
- Planner still ignores the partial index: verify the query includes the exact matching constant predicate (e.g., `status = 'open'`) rather than a bind variable the planner cannot prove matches.
- `Index Only Scan` still shows thousands of `Heap Fetches`: table has heavy churn and unvacuumed pages—run `VACUUM` and tune per-table autovacuum settings.

## Sources (checked 2026-12-23)
- PostgreSQL Official Documentation: Partial Indexes (Section 11.8) (https://www.postgresql.org/docs/current/indexes-partial.html)
- PostgreSQL Official Documentation: Index-Only Scans and Covering Indexes (Section 11.9) (https://www.postgresql.org/docs/current/indexes-index-only-scans.html)
- PostgreSQL Official Documentation: CREATE INDEX (CONCURRENTLY & Partitioned Tables) (https://www.postgresql.org/docs/current/sql-createindex.html)
