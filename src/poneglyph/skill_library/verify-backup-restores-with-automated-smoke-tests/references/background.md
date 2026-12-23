# Verify database and file backups with automated restore smoke tests: background

## Notes
Test **point-in-time recovery (PITR)** separately if your database uses WAL archiving, because base backup + WAL replay fails differently than logical `pg_dump`.

## Result format
Automated restore-test script with blocked outbound effects, verified restored data/manifest integrity, restoration duration vs. RTO and recovered data age vs. RPO metrics, and clean teardown.

## Failure cases
- Restore fails due to PostgreSQL major-version mismatch: pin the restore container image to the exact production database major version.
- Restore test itself silently stops running: wire a dead-man's-switch heartbeat alert that fires if no green restore report arrives within 8 days.

## Sources (checked 2026-12-23)
- PostgreSQL Backup & Restore Docs, SQLite `PRAGMA integrity_check`, and Restic Repository Checks (https://www.postgresql.org/docs/current/backup.html ; https://www.sqlite.org/pragma.html#pragma_integrity_check ; https://restic.readthedocs.io/en/v0.16.2/045_working_with_repos.html)
- Google SRE Book, Data Integrity (https://sre.google/sre-book/data-integrity/)
