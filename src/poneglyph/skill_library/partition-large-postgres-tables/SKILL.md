---
name: partition-large-postgres-tables
description: "Use this when a PostgreSQL table has hundreds of millions of rows with time-based retention or tenant-heavy access and queries or vacuum suffer. Covers declarative range/list/hash partitioning, partition pruning, creating partitions ahead (pg_partman), dropping old partitions for retention, unique constraints including the partition key, and migrating an existing table."
metadata:
  version: "1.0.1"
  tags: "postgres-partitioning, partitioning, partition-pruning, pg-partman, retention, range-partition, postgresql"
  example-task: "Our 2B-row metrics table needs 90-day retention; DELETE jobs take hours. Convert to monthly partitions and drop old data cheaply."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Partition large postgres tables

## Decision table

| Situation | Do |
| --- | --- |
| Time-series with retention | RANGE on timestamp, DROP or DETACH old partitions |
| Many tenants, few huge | LIST or HASH on tenant_id |
| Partitions must exist before inserts | pg_partman or a cron that creates future partitions plus a DEFAULT partition alarm |
| Existing big table | create partitioned table, attach old table as one partition with a matching CHECK constraint, then move data |

## Commands and code

```sql
CREATE TABLE metrics (ts timestamptz NOT NULL, device_id bigint, v double precision, PRIMARY KEY (device_id, ts)) PARTITION BY RANGE (ts);
CREATE TABLE metrics_2026_01 PARTITION OF metrics FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
ALTER TABLE metrics DETACH PARTITION metrics_2025_09 CONCURRENTLY;  -- PG 14+; not in a transaction block, not with a DEFAULT partition
DROP TABLE metrics_2025_09;
EXPLAIN SELECT * FROM metrics WHERE ts >= now() - interval '1 day';  -- check pruning
```

## Pitfalls

- Primary keys and unique constraints must include the partition key.
- Queries without the partition key in WHERE scan all partitions.
- Thousands of partitions slow planning; keep counts in the low hundreds.
- Rows outside all ranges fail to insert unless a DEFAULT partition exists, and a filled DEFAULT blocks creating overlapping partitions.
