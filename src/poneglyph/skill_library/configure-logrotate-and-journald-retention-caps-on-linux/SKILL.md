---
name: configure-logrotate-and-journald-retention-caps-on-linux
description: "use this when bounding disk consumption from `/var/log` text logs and `systemd-journald` binary journals on Linux servers so runaway logs never fill the root filesystem and crash services. Not for centralized SIEM/ELK log ingestion."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, linux, logrotate, journald, disk-management"
  example-task: "Cap systemd-journald disk usage to 500M and configure daily compressed `logrotate` rules for `/var/log/app/*.log`."
---
# Configure logrotate and journald retention caps on Linux

## When to use / not
- Hardening any Linux VM or container host against 100%-full `/var/log` outages, or cleaning up bloated journal files.
- Designing multi-terabyte centralized log shipping pipelines (Loki, OpenSearch, Datadog).

## Steps
1. Cap `systemd-journald` cleanly via a drop-in `/etc/systemd/journald.conf.d/99-retention.conf` starting with the `[Journal]` section header, setting `SystemMaxUse=500M`, `SystemKeepFree=1G`, `MaxFileSec=1week`, and `MaxRetentionSec=30day`, then restart `systemd-journald`.
2. Reclaim existing bloated journal space immediately by rotating active files first (`sudo journalctl --rotate`) because `--vacuum-size=500M` / `--vacuum-time=14d` only prune archived journals, then verify via `journalctl --disk-usage`.
3. For file-based logs under `/var/log/app/*.log`, add `/etc/logrotate.d/myapp` with size AND time bounds (`daily`, `maxsize 100M`, `rotate 14`, `compress`, `delaycompress`, `missingok`, `notifempty`, `create 0640 appuser adm`), aligning your logrotate timer interval (e.g., hourly vs. daily) with peak write volume and verifying retention requirements before enabling deletion.
4. Handle open file descriptors properly: prefer signaling the daemon to reopen logs in `postrotate` (e.g., `kill -USR1` or `systemctl reload`)—use `copytruncate` ONLY if the app cannot reopen logs on signal (noting `copytruncate` can drop lines written mid-copy).
5. Dry-run the rotation config with `sudo logrotate -d /etc/logrotate.d/myapp` to catch permission errors (`su user group` required if parent directory is group/world-writable) before cron/timer runs it.
6. Verify the systemd `logrotate.timer` is active (`systemctl status logrotate.timer`) and alert when `/var/log` or `/` exceeds 80% disk usage.

## Pitfalls
- Deleting an open log file with `rm /var/log/app.log` while the daemon still holds the file descriptor—disk space is NOT freed until the process reopens or restarts.
- Assuming `maxsize` rotates logs instantaneously—`maxsize` is only evaluated when `logrotate` runs, so pair it with a sufficiently frequent timer (e.g., hourly) for high-volume services.
- Forgetting `su <user> <group>` on non-root-owned log directories, causing `logrotate` to skip the file silently with an insecure-permissions warning.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
