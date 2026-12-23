---
name: automate-database-backup-restore-drills-in-staging
description: "use this when setting up scheduled automated restore tests of production database backups into an isolated staging/ephemeral instance to verify backup integrity, measure RTO, and catch silent corruption before an outage. Not for writing raw backup scripts from scratch."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, backups, disaster-recovery, staging, automation"
  example-task: "Schedule a weekly CI job that restores the latest encrypted PostgreSQL backup into an isolated container and runs integrity assertions."
---
# Automate database backup restore drills in staging

## When to use / not
- You already take automated database backups (pgBackRest, WAL-G, `pg_dump`, RDS snapshots) and need continuous proof they actually restore cleanly.
- Initial production backup encryption/retention policy design (set up encrypted off-site backups first).

## Steps
1. Provision a strictly ISOLATED restore target (ephemeral VM, container, or isolated staging VPC) with ZERO outbound network access to production webhooks, email/SMS providers, or payment APIs.
2. Schedule a weekly (or daily for tier-1 DBs) automated job that fetches the LATEST production backup/snapshot (plus WAL segments for PITR) using read-only backup-bucket credentials.
3. Time the entire restore end-to-end (download + decrypt + restore + WAL replay) to record actual restore duration and compare it against your target RTO.
4. Run deterministic verification queries against the restored DB: verify a known canary/test transaction timestamp to measure actual data lag against your target RPO, plus table counts, schema version, index health (`amcheck` on Postgres), and critical domain invariants.
5. Guarantee teardown of the ephemeral restored instance and scrubbing of temporary volumes in a `trap` / `finally` handler (plus an automated TTL) so cleanup runs even if the drill fails or aborts.
6. Emit a metric/alert on BOTH restore failure AND missing drill execution (dead-man's switch) so a silently disabled cron job triggers an alert.

## Pitfalls
- Checking only that the backup file is non-zero bytes—corrupt archives, missing WAL segments, or expired KMS keys only surface during an actual restore.
- Restoring production data into a shared staging environment that has background workers connected to live customer email or Stripe APIs.
- Forgetting to measure elapsed restore time until a 500 GB outage reveals a 6-hour restore bottleneck.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
