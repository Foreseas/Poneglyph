# Background: Postgres backups

## Notes
pg_dump produces a transactionally consistent logical snapshot of a single database. Cluster-wide objects (roles, tablespaces) live outside any database, hence pg_dumpall --globals-only. Custom and directory formats are compressed and allow selective and parallel restore with pg_restore; the directory format also allows parallel dumps. Physical backups copy the data files; combined with an unbroken sequence of archived WAL files they allow point-in-time recovery. Since PostgreSQL 12, recovery is configured in postgresql.conf with recovery.signal instead of recovery.conf. PostgreSQL 17 added incremental base backups (pg_basebackup --incremental, pg_combinebackup) based on WAL summarisation.

## Result format
The chosen strategy with schedule and retention, exact commands or tool configuration, the restore procedure step by step, and a restore-drill checklist with RPO and RTO.

## Failure cases
- archive_command silently failing: WAL piles up in pg_wal and PITR breaks; alert on pg_stat_archiver failures and disk usage.
- Restore fails on missing roles or extensions: restore globals first and install the same extension versions.
- Dump of a huge database takes hours and blocks migrations: switch to physical backups or run pg_dump against a replica.

## Sources (checked 2026-12-14)
- PostgreSQL documentation, Chapter Backup and Restore (SQL dump, continuous archiving and PITR).
- PostgreSQL reference pages: pg_dump, pg_dumpall, pg_restore, pg_basebackup, pg_combinebackup, pg_verifybackup.
- PostgreSQL 17 release notes (incremental backup).
