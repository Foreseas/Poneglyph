---
name: automate-local-backups-with-restic
description: "use this when setting up encrypted, deduplicated, incremental backups of project folders, databases or home directories to an external drive, SFTP or S3-compatible bucket using restic—with retention pruning and restore drills. Not for high-availability live VM replication or zero-RPO database clustering."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, backups, restic, linux, disaster-recovery"
  example-task: "Create an automated nightly encrypted restic backup with exclude rules, weekly pruning, repository integrity checks and a verified test restore."
---
# Automate local backups with restic

## When to use / not
- Use for developer workstations, home servers, small VPS instances and durable local/remote file archives.
- Not for live hot-copying running SQLite/Postgres data files directly (dump databases cleanly first).

## Steps
1. Follow 3-2-1 backup design (3 copies, 2 media types, 1 offsite), initialize with restic init -r <repo>, and store the repository password safely OUTSIDE the backed-up machine (password manager + printed recovery copy—losing it makes backups permanently unreadable).
2. Configure clean includes/excludes (--exclude-file for node_modules, caches, build artifacts, .venv) and pass database dumps created atomically beforehand (e.g. pg_dump / sqlite3 .backup) instead of copying active DB files mid-write.
3. Automate via systemd timer or cron with `RESTIC_REPOSITORY`, `RESTIC_PASSWORD_FILE` (chmod 600) and explicit backup paths; run `restic backup --one-file-system --exclude-caches /path/to/data` with non-interactive logging and alert on non-zero exit codes.
4. Dry-run retention before pruning: test `restic forget --dry-run --keep-daily 7 --keep-weekly 4 --keep-monthly 12`, then apply with `--prune` once verified (run prune less frequently if remote S3 egress/API costs matter).
5. Verify recoverability regularly: run `restic check` (add `--read-data-subset=5%` periodically) and perform a real test restore into a fresh private directory (`mktemp -d` with `chmod 700`, e.g. `restic restore latest --target "$RESTORE_DIR" --include <path>`) checking file contents and permissions.

## Pitfalls
- Never testing a restore or keeping the only copy of the restic password on the laptop you are backing up.
- Copying an active SQLite or PostgreSQL data directory directly without a consistent dump/snapshot: restores corrupted databases.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
