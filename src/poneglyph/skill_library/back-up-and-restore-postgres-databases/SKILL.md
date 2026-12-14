---
name: back-up-and-restore-postgres-databases
description: "use this when setting up, choosing or testing PostgreSQL backups and restores: pg_dump formats and what they leave out (roles, tablespaces), pg_dumpall globals, parallel dump and restore, version rules, restore options, physical base backups with WAL archiving for point-in-time recovery, incremental backups in PostgreSQL 17, backup tools, verification and regular restore drills. Not for major version upgrades (upgrade-postgres-major-versions) or anonymised copies for test environments (anonymize-data-for-non-production)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "postgres, postgresql, backup, restore, pg-dump, pg-restore, pitr, wal-archiving, pg-basebackup, disaster-recovery, database"
  example-task: "Our only Postgres backup is a nightly plain SQL pg_dump of the app database; design a backup that lets us restore to any minute of the last 7 days and prove it works."
---

# Back up and restore Postgres databases

## When to use / not

Use for self-managed PostgreSQL. Managed services: use their snapshots and PITR, but still run restore drills and keep a logical export. Siblings: version upgrades -> upgrade-postgres-major-versions; masked copies -> anonymize-data-for-non-production.

## Choose the backup type

| Need | Use |
| --- | --- |
| Small to medium single database, portable, per-table restore | logical: `pg_dump -Fc` (custom) or `-Fd -j N` (directory, parallel) |
| Whole cluster, minimal data loss, restore to a point in time | physical: base backup + continuous WAL archive |
| Many TB, retention policies, encryption, parallelism | a backup tool such as pgBackRest or Barman on top of physical backups |

## Logical backups

- `pg_dump -Fc -f app.dump appdb` takes a consistent snapshot of one database while it stays online.
- It does not include roles, role passwords or tablespaces: also run `pg_dumpall --globals-only > globals.sql`.
- Plain SQL dumps (default `-Fp`) can only be restored with psql, not selectively and not in parallel; prefer `-Fc` or `-Fd`.
- Use the pg_dump of the newest version involved (it can dump older servers); restoring into an older major version is not supported.
- Restore: create roles first, then `pg_restore -d appdb --no-owner --role=app -j 4 --exit-on-error app.dump`; `--clean --if-exists` to replace objects; `--single-transaction` for all-or-nothing (cannot be combined with `-j`). Extensions must be installable on the target.
- A long dump holds ACCESS SHARE locks: DDL such as ALTER TABLE waits behind it.

## Physical backups and PITR

1. Set `wal_level = replica` (default), `archive_mode = on` and an `archive_command` (or `archive_library`) that copies each WAL segment to durable storage and fails if the copy fails.
2. Take base backups with `pg_basebackup -D /backup/base -Ft -z -P -X stream` (or the backup tool) on a schedule.
3. PostgreSQL 17: incremental backups with `pg_basebackup --incremental=previous_manifest` (needs `summarize_wal = on`), merged with `pg_combinebackup` before restore.
4. Restore to a time: restore the base backup, set `restore_command` and `recovery_target_time`, create `recovery.signal` in the data directory (PostgreSQL 12+), start the server, check, then promote.
5. Never copy a running data directory with plain file copy outside the backup API.

## Verify

- `pg_verifybackup` for base backups (PostgreSQL 13+); `pg_restore -l app.dump` lists contents of a dump.
- Restore drill on a schedule into a scratch server: measure restore time (RTO) and data loss window (RPO), run row-count and application smoke checks.
- Keep 3-2-1: three copies, two media, one off-site and encrypted; monitor archive failures (`pg_stat_archiver`).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
