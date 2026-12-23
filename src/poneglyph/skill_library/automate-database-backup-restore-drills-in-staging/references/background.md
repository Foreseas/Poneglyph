# Automate database backup restore drills in staging: background

## Notes
An untested backup is not a backup. Automated restore drills convert disaster recovery from a stressful guesswork exercise into a boring, timed metric.

## Result format
Scheduled restore-drill job emitting weekly pass/fail status, measured restore duration vs. target RTO, canary-transaction data lag vs. target RPO, integrity checks, and verified teardown confirmation.

## Failure cases
- Restore fails with missing WAL segment—check `archive_command` error logs and backup retention window so base backups are never pruned before WAL replay starts.
- Decryption fails due to rotated KMS key—verify backup-reader IAM policy includes decrypt permission on historical key versions.
- Restore exceeds target RTO—switch from logical `pg_dump` to physical block-level backups (pgBackRest/WAL-G) with parallel restore workers.

## Sources (checked 2026-12-23)
- PostgreSQL Documentation Backup and Restore (PITR): https://www.postgresql.org/docs/current/continuous-archiving.html
- NIST SP 800-34 Contingency Planning and Backup Testing Guide: https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final
- pgBackRest Official User Guide (Restore and Verify): https://pgbackrest.org/user-guide.html#restore
