---
name: upgrade-postgres-major-versions
description: "use this when moving PostgreSQL to a new major release. Choose pg_upgrade or a logical subscriber, rehearse compatibility checks, fence writes, synchronize sequences and define the rollback boundary."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "postgresql-upgrade, pg-upgrade, logical-replication, rollback, wal"
  example-task: "Move a PostgreSQL 16 database to 18 with a short outage and a fallback before writes resume."
---

# Upgrade PostgreSQL across major versions

## When to use

Collect source and target major versions, extensions, tablespaces, write rate, replica topology and allowed outage. Use the normal package update procedure for a minor release within a major.

## Prerequisites

Example target is PostgreSQL 18. Require a tested independent restore, a timed rehearsal, source and target binaries, cluster owner access and capacity for both clusters and retained WAL.

## Decision table

| Situation | Action |
| --- | --- |
| Stop window fits a rehearsed copy | Prefer default `pg_upgrade` copy mode. Preserve the stopped source. |
| Space or copy time is limiting | Rehearse filesystem-supported `--clone` or provision more space. Hard links change rollback safety. |
| Need a short write pause | Use native logical replication per database only if every required object has a migration plan. |

## Steps / commands

1. Run in each source database. Check target extension libraries, collation providers, encoding, checksums and every intervening major's release notes. Rehearse application queries and restore.

```sql
SHOW server_version;
SHOW data_checksums;
SELECT extname, extversion FROM pg_extension ORDER BY 1;
SELECT slot_name, slot_type, active, restart_lsn FROM pg_replication_slots;
```

2. **Copy path.** Initialize a fresh compatible target. PostgreSQL 18 `initdb` enables checksums by default. If the source has them off, use `--no-data-checksums` for matching initialization. Run the new binary as cluster owner from a private writable directory with absolute paths and distinct ports. Use the actual source port for a live check.

```bash
args=(-b "$oldbin" -B "$newbin" -d "$olddata" -D "$newdata" -p "$oldport" -P "$newport")
"$newbin/pg_upgrade" --check --copy "${args[@]}"
```

3. Resolve every blocker. Fence clients and scheduled writers, drain sessions, stop both clusters cleanly and rerun the same command without `--check`. Merge authentication and settings, start only the target and follow generated extension, reindex and statistics instructions. Rebuild standbys as planned.
4. **Logical path instead.** Provision roles, compatible schema and extensions on the target. Freeze DDL. Set publisher `wal_level=logical` and budget slots, senders, workers and WAL disk. Ensure replica identity for updates and deletes. Include a keyed marker table. On the subscriber, load `publisher_conninfo` privately in psql with the required credentials and `sslmode=verify-full`. Protect statement logs.

```sql
-- Publisher
CREATE PUBLICATION move_pub FOR TABLE public.orders, public.cutover_marker;
-- Subscriber, outside a transaction, initially empty tables
CREATE SUBSCRIPTION move_sub CONNECTION :'publisher_conninfo' PUBLICATION move_pub;
```

5. Verify the complete expected table list and `srsubstate='r'` in `pg_subscription_rel`. Watch `pg_stat_subscription` and publisher slot WAL. Fence all source writers, drain transactions, commit a unique marker and wait until it is visible on the subscriber for each stream.
6. Disable the caught-up subscription with `ALTER SUBSCRIPTION move_sub DISABLE;`. For each sequence copy source `last_value` and `is_called` using `setval` on the target before writes. Migrate large objects separately. Keep the source fenced while switching clients.

## Pitfalls

- Logical replication omits DDL, sequence state and large objects. A quiet receiver alone cannot prove apply completion.
- **Destructive boundary.** Starting a target upgraded with `--link` makes the linked source unsafe to restart. Keep an independent backup and defer old-cluster deletion. PostgreSQL 18 copies most optimizer statistics by default. Earlier targets differ.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
