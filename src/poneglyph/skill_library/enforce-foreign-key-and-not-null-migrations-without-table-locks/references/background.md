# Add foreign key and NOT NULL constraints without table locks: background

## Notes
Two-phase `NOT VALID` + `VALIDATE CONSTRAINT` separates metadata locking from the heavy table scan, keeping production traffic flowing.

## Result format
Enforced referential and non-null integrity on large live tables with bounded lock timeouts and separate validation transactions.

## Failure cases
- `VALIDATE CONSTRAINT` fails on a violating row: query the offending rows, fix or quarantine them, and re-run `VALIDATE CONSTRAINT`.
- Parent delete slows down dramatically: create a concurrent B-tree index on the child's foreign-key column.

## Sources (checked 2026-12-23)
- PostgreSQL Documentation: `ALTER TABLE` (`NOT VALID` and `VALIDATE CONSTRAINT`) (https://www.postgresql.org/docs/current/sql-altertable.html)
- PostgreSQL Documentation: Constraints (https://www.postgresql.org/docs/current/ddl-constraints.html)
