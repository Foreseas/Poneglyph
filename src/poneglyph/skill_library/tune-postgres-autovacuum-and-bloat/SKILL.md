---
name: tune-postgres-autovacuum-and-bloat
description: "Use this when PostgreSQL tables or indexes bloat, queries slow down over time, or you see transaction ID wraparound warnings. Covers reading pg_stat_user_tables, per-table autovacuum scale factors for large tables, long-running transactions and replication slots blocking cleanup, pg_repack vs VACUUM FULL, and wraparound emergencies."
metadata:
  version: "1.0.1"
  tags: "postgres-vacuum, autovacuum, bloat, wraparound, pg-repack, dead-tuples, postgresql"
  example-task: "Our 500M-row events table grows 30% per month though rows are deleted; autovacuum never seems to finish. Diagnose and fix."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Tune postgres autovacuum and bloat

## Decision table

| Situation | Do |
| --- | --- |
| Large table vacuumed too rarely | per-table autovacuum_vacuum_scale_factor 0.01 or a fixed threshold |
| Dead tuples not removed | find old xmin: long transactions, idle in transaction sessions, abandoned replication slots, hot_standby_feedback |
| Vacuum too slow | raise autovacuum_vacuum_cost_limit, maintenance_work_mem; more workers only help with many tables |
| Reclaim disk space online | pg_repack (needs a primary key or a unique index on NOT NULL columns), not VACUUM FULL (ACCESS EXCLUSIVE lock) |

## Commands and code

```sql
SELECT relname, n_dead_tup, n_live_tup, last_autovacuum FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10;
SELECT pid, state, xact_start, query FROM pg_stat_activity WHERE xact_start < now() - interval '15 min';
SELECT slot_name, active, restart_lsn FROM pg_replication_slots;
ALTER TABLE events SET (autovacuum_vacuum_scale_factor = 0.01, autovacuum_vacuum_insert_scale_factor = 0.01);
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;
```

## Pitfalls

- An idle-in-transaction session pins the xmin horizon (regular tables of its own database, shared catalogs cluster-wide); set idle_in_transaction_session_timeout.
- Plain VACUUM rarely returns space to the OS; it makes space reusable.
- Insert-only tables were not autovacuumed for visibility maps before PG 13; check autovacuum_vacuum_insert_threshold.
- Near wraparound, PostgreSQL forces anti-wraparound vacuums that cannot be cancelled by lock conflicts; plan freezing early.
