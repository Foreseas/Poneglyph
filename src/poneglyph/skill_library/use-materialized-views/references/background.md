# Use materialized views for expensive aggregations: result format and failure cases

## Result format

Return the DDL, schedule, last successful start and finish, runtime and dashboard latency. On a fixed fixture compare both directions with `EXCEPT ALL`. Hold the advisory lock in another transaction and confirm a skipped run leaves freshness unchanged.

## Failure cases

- If uniqueness fails, recheck the full grouping grain. If refresh times out, check blockers and I/O before increasing the timeout. A rolled-back refresh preserves the previous committed contents.
- If totals disagree near midnight, verify the input type and time zone. Compare the same snapshot or quiescent dataset so new orders cannot skew the test.

## Sources

- [PostgreSQL 18 materialized view creation](https://www.postgresql.org/docs/18/sql-creatematerializedview.html)
- [PostgreSQL 17 refresh requirements](https://www.postgresql.org/docs/17/sql-refreshmaterializedview.html)
- [PostgreSQL 16 ownership](https://www.postgresql.org/docs/16/sql-refreshmaterializedview.html)
- [Transaction advisory locks](https://www.postgresql.org/docs/18/functions-admin.html)
- [psql conditionals and exit codes](https://www.postgresql.org/docs/18/app-psql.html)
