# Query CSV and Parquet with DuckDB: background

## Notes
DuckDB runs in-process and is column-oriented.

## Result format
Query, row counts in/out, output file path.

## Failure cases
- Out of memory: lower threads or add temp_directory.
- Sniffer error on messy CSV: pass `store_rejects=true` (not `ignore_errors=true` alone, which silently drops malformed rows) and query `reject_errors` / `reject_scans` to reconcile every rejected row.

## Sources (checked 2026-12-21)
- DuckDB documentation, CSV import (duckdb.org/docs)
- Apache Parquet file format (parquet.apache.org)
