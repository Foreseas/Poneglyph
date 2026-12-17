# Background: SQL window functions

## Notes
- SQL standard and PostgreSQL documentation (Window Function Calls, section 4.2.8): the default frame option is RANGE UNBOUNDED PRECEDING, which is the same as RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW; with ORDER BY this sets the frame to all rows from the partition start through the current row's last ORDER BY peer. PostgreSQL docs explicitly warn that last_value and nth_value consider only rows up to the current row under the default frame.
- PostgreSQL 11 added RANGE with offset PRECEDING/FOLLOWING, GROUPS mode and frame exclusion.
- SQL Server docs (OVER clause): RANGE is only supported with UNBOUNDED and CURRENT ROW; default frame RANGE UNBOUNDED PRECEDING AND CURRENT ROW when ORDER BY is given.
- MySQL 8.0 reference, Window Function Frame Specification: same default; supports RANGE with temporal intervals.
- QUALIFY: documented in BigQuery, Snowflake, DuckDB, Databricks SQL.
- Logical query processing order: FROM, WHERE, GROUP BY, HAVING, window functions, SELECT, DISTINCT, ORDER BY, LIMIT.

## Result format
Corrected SQL, a sentence on why the old result was wrong, a tiny sample table showing the difference, and the index suggestion.

## Failure cases
- Database version without window functions (MySQL 5.7): rewrite with correlated subqueries or variables, or upgrade.
- Huge partitions with unbounded frames: memory and spill; pre-aggregate.
- Results differ between databases: compare default NULL order and frame support first.

## Sources (checked 2026-12-17)
- PostgreSQL documentation, Window Functions tutorial, Window Function Calls, Window Functions list.
- Microsoft Learn, SELECT - OVER clause (Transact-SQL).
- MySQL 8.0 Reference Manual, Window Functions.
- BigQuery and Snowflake documentation, QUALIFY clause.
