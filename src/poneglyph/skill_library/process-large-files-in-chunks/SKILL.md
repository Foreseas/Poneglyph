---
name: process-large-files-in-chunks
description: "Use this when a script or service loads a large CSV, JSON or log file into memory and crashes or is slow. Covers streaming readers (csv module, pandas chunksize, ijson, NDJSON), Polars/DuckDB for out-of-core queries, memory estimation, compression streams, and parallelism without loading everything."
metadata:
  version: "1.0.0"
  tags: "large-files, streaming, chunking, pandas-chunksize, duckdb, polars, memory"
  example-task: "A 30 GB CSV needs aggregation by customer; pandas.read_csv runs out of memory on a 16 GB machine. Process it efficiently."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Process large files in chunks

## Decision table

| Situation | Do |
| --- | --- |
| Aggregations or filters with SQL | DuckDB over the file directly (out-of-core) |
| DataFrame workflow | Polars scan_csv lazy + streaming collect |
| Row-by-row transform | csv module / readers with chunksize and write as you go |
| Huge single JSON array | incremental parser (ijson) or convert to NDJSON |

## Commands and code

```python
import duckdb
duckdb.sql("""SELECT customer_id, sum(amount) FROM read_csv_auto('orders.csv.gz')
             GROUP BY 1""").write_parquet('totals.parquet')
import polars as pl
pl.scan_csv('orders.csv').group_by('customer_id').agg(pl.col('amount').sum()).collect(engine='streaming')
for chunk in pd.read_csv('orders.csv', chunksize=500_000, dtype={'customer_id': 'int64'}): ...
```

## Pitfalls

- pandas object dtype for strings uses many times the file size in memory; specify dtypes or use pyarrow-backed dtypes.
- Type inference on the first rows fails later in the file; set dtypes explicitly.
- Aggregations across chunks need a combine step (partial sums), not per-chunk results.
- Converting to Parquet once makes all later processing far faster.
