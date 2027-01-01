---
name: choose-parquet-partitioning-and-file-sizes
description: "Use this when writing data lakes or analytics tables in Parquet (with or without Iceberg/Delta). Covers partition column choice and cardinality, small-file problems, target file and row group sizes, sorting/clustering for predicate pushdown, compaction, and schema evolution limits."
metadata:
  version: "1.0.1"
  tags: "parquet, data-lake, partitioning, small-files, iceberg, delta-lake, compaction"
  example-task: "Our S3 lake has 4 million tiny Parquet files partitioned by user_id and queries take minutes. Fix layout."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Choose parquet partitioning and file sizes

## Decision table

| Situation | Do |
| --- | --- |
| Partition column | low cardinality used in most filters (date, region); never ids |
| File size | target 128 MB-1 GB per file; compact small files regularly |
| Within-file pruning | sort or Z-order by frequent filter columns; row groups ~128 MB |
| Need ACID, schema evolution, hidden partitioning | table format (Iceberg, Delta) instead of raw directories |

## Commands and code

```python
(df.repartition('event_date')
   .sortWithinPartitions('customer_id')
   .write.partitionBy('event_date')
   .option('maxRecordsPerFile', 5_000_000)
   .parquet('s3://lake/events/'))
# Iceberg (SQL): CALL catalog.system.rewrite_data_files('db.events')
```

## Pitfalls

- Each partition directory with many writers creates many files; repartition by the partition column before writing.
- Over-partitioning (date + hour + country) makes most partitions tiny.
- Renaming or retyping columns in plain Parquet breaks readers; table formats track ids.
- Listing millions of objects on S3 dominates query planning; table formats avoid directory listing.
