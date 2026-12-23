---
name: verify-backup-restores-with-automated-smoke-tests
description: "use this when ensuring scheduled database dumps or encrypted file backups actually restore cleanly by running an automated periodic restore into an isolated sandbox and verifying checksums, row counts, and recovery time (RTO). Not for configuring initial backup creation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, backups, disaster-recovery, testing, databases, devops"
  example-task: "Your nightly PostgreSQL `pg_dump` job has reported exit 0 for 6 months, but nobody has tested restoring it; build an automated weekly restore drill."
---
# Verify database and file backups with automated restore smoke tests

## When to use / not
- Use for any production database or critical file backup to prove backups are readable, decryptable, and complete.
- Not for setting up local restic backup schedules from scratch (see automate-local-backups-with-restic).

## Steps
1. **Treat an untested backup as non-existent:** schedule an automated restore test (weekly or monthly) in an **isolated ephemeral container or throwaway VM** with **outbound egress and external side effects blocked** (preventing restored workers from sending real emails, webhooks, or hitting prod APIs).
2. **Test the full decryption and decompression path:** fetch the latest backup directly from the offsite bucket/repo using a dedicated read-only restore credential and verify encryption keys/passphrases actually work.
3. **Run structural + semantic smoke assertions** on the restored data: for SQLite require `PRAGMA integrity_check` to return a single `ok` row; for PostgreSQL use `psql -v ON_ERROR_STOP=1` (plain SQL) or `pg_restore --exit-on-error` (archive dumps), verify critical table row counts and data freshness (`MAX(created_at)`), and run representative read queries; for file backups, verify restored files against a checksum manifest (note that `restic check --read-data-subset=5%` samples repository packs rather than proving a full file restore).
4. **Compare measured restoration duration against your RTO target** and **recovered data age against your RPO target**, alerting whenever either drifts past budget.
5. **Tear down the temporary restore environment cleanly** after assertions finish (scrubbing restored sensitive data from scratch disks) and alert immediately on any failure or missing test run (dead-man's switch).
6. Maintain a **1-page human-readable restore runbook** verified during every drill so an on-call engineer can execute a manual restore under stress.

## Pitfalls
- Checking only that the backup file is >0 bytes—corrupt gzip streams, missing WAL segments, or wrong encryption keys still produce non-empty files.
- Restoring a production database into a staging environment that still has live webhook/email workers enabled.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
