---
name: configure-postgresql-logical-replication-publications
description: "use this when setting up PostgreSQL logical replication (`PUBLICATION` and `SUBSCRIPTION`) for zero-downtime major version upgrades, selective table streaming, or analytics replicas while safeguarding WAL disk usage. Not for physical streaming standby HA failover."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, postgresql, logical-replication, upgrades, sql"
  example-task: "Create a PostgreSQL publication and subscription for selective table replication with monitored replication slot lag."
---
# Configure PostgreSQL logical replication publications

## When to use / not
- Streaming specific tables to another PostgreSQL cluster or performing a near-zero-downtime major version upgrade (e.g., PG 15 → PG 17).
- Full-cluster synchronous high-availability failover (use physical streaming replication / Patroni instead).

## Steps
1. On the publisher, set `wal_level = logical` (requires a PostgreSQL restart), confirm `max_replication_slots` and `max_wal_senders` have headroom, and set `max_slot_wal_keep_size` alongside free-disk monitoring (note: WAL eviction enforces at checkpoints, so disk can still grow transiently between checkpoints).
2. Verify every replicated table has a `PRIMARY KEY` (or set `REPLICA IDENTITY FULL` / `USING INDEX` if needed)—without a replica identity, `UPDATE` and `DELETE` statements on published tables will fail.
3. Create a dedicated least-privilege replication role (`CREATE ROLE repl_user WITH REPLICATION LOGIN PASSWORD '...'`), grant `SELECT` on published tables, and restrict access in `pg_hba.conf` over TLS (`hostssl`).
4. Create the publication on the publisher (`CREATE PUBLICATION app_pub FOR TABLE orders, customers;`) and ensure identical table schemas already exist on the subscriber (logical replication does NOT automatically replicate DDL).
5. Create the subscription on the subscriber (`CREATE SUBSCRIPTION app_sub CONNECTION 'host=... sslmode=verify-full user=repl_user ...' PUBLICATION app_pub;`) and monitor initial table sync in `pg_subscription_rel` (`srsubstate = 'r'` means ready).
6. Monitor replication lag and slot health continuously via `pg_stat_replication` and `pg_replication_slots` (`confirmed_flush_lsn`, `wal_status`) on the publisher; remember sequences are NOT replicated automatically (sync sequence values before cutover).

## Pitfalls
- Leaving `max_slot_wal_keep_size = -1` (unlimited)—if the subscriber goes offline for a weekend, retained WAL fills the primary disk and crashes production.
- Assuming `ALTER TABLE` DDL or `SERIAL`/`IDENTITY` sequence counters replicate automatically—they do not, causing duplicate-key errors right after cutover.
- Forgetting to drop an unused replication slot after testing or decommissioning a subscriber.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
