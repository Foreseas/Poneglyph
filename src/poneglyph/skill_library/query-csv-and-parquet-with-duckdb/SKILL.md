---
name: query-csv-and-parquet-with-duckdb
description: "use this when you need to explore, join, aggregate or convert local CSV/Parquet/JSON files with SQL using DuckDB without a database server, including type detection, globbing, memory limits and export. Not for multi-user transactional workloads."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "duckdb, sql, data-analysis, parquet, csv"
  example-task: "Join a 2 GB CSV export with a Parquet lookup table and write monthly totals to Parquet."
---
# Query CSV and Parquet with DuckDB

## When to use / not
- Use for single-user analytics on files.
- Not for OLTP or concurrent writers.

## Steps
1. Peek: SELECT * FROM read_csv('sales.csv') LIMIT 10;
2. Check detected types: DESCRIBE SELECT * FROM read_csv('sales.csv'); force types with types={'customer_id':'VARCHAR'} and dateformat='%d.%m.%Y'.
3. Read many files: read_parquet('data/*/*.parquet', hive_partitioning=true) so folder keys become columns.
4. Join and aggregate with ordinary SQL; filter early so Parquet pushdown skips row groups.
5. Export: COPY (SELECT ...) TO 'monthly.parquet' (FORMAT parquet, COMPRESSION zstd);
6. For large jobs SET memory_limit='4GB'; SET temp_directory='/tmp/duck';

## Pitfalls
- Auto-detected integer IDs lose leading zeros: force VARCHAR.
- European decimal commas: set decimal_separator=','.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
