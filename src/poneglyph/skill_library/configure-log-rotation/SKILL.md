---
name: configure-log-rotation
description: "use this when file logs grow unchecked or a daemon keeps writing to a renamed log. Set logrotate size and time rules, reopen writer descriptors, and budget persistent and volatile systemd journals."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 16/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "log-rotation, logrotate, journald, nginx, linux"
  example-task: "Keep web logs within a disk budget and prove the service follows the new log after rotation."
---

# Configure log rotation and journal limits

## When to use

Identify each sink by file path or unit. Use the writer's own retention for application-managed logs. Avoid two rotators on the same file.

## Prerequisites

Use logrotate, a known invocation schedule and root-managed configuration. The example assumes an active nginx master under systemd 252+ with `--kill-whom` and a root-controlled log directory.

## Decision table

| Situation | Action |
| --- | --- |
| Writer supports reopen | Rename, create with correct owner and signal the writer. Delay compression for late closes. |
| Writer cannot reopen | Prefer native rotation or a logging pipe. Use `copytruncate` only if loss between copy and truncate is acceptable. |
| Persistent journal in `/var/log/journal` | Use `SystemMaxUse` and `SystemKeepFree`. |
| Volatile journal in `/run/log/journal` | Use the separate `Runtime` limits. |

## Steps / commands

1. Inspect `systemctl cat logrotate.timer`, cron, `systemctl kill --help`, `systemctl show -p MainPID nginx`, `stat /var/log/nginx/access.log` and `journalctl --disk-usage`. Check existing wildcard stanzas.
2. Replace any overlapping rule. Adapt the file identity to the actual opener. Here the master runs as root.

```text
/var/log/nginx/access.log {
    daily
    maxsize 100M
    rotate 7
    missingok
    notifempty
    compress
    delaycompress
    create 0640 root root
    postrotate
        systemctl kill --kill-whom=main --signal=USR1 nginx.service
    endscript
}
```

3. Run `sudo logrotate --debug /etc/logrotate.conf`. Schedule checks often enough for peak bytes per second × interval, including timer jitter. Budget seven archives plus the active file and compression workspace. Allow for several rotations per day.
4. For journal input, create `/etc/systemd/journald.conf.d/60-budget.conf`. Adapt these sample limits to the filesystem budget.

```ini
[Journal]
SystemMaxUse=1G
SystemKeepFree=2G
RuntimeMaxUse=128M
RuntimeKeepFree=64M
```

5. Apply with `sudo systemctl restart systemd-journald`. **Destructive retention test** — set `test_config` to an isolated test file and force only its test stanza with `sudo logrotate --force "$test_config"`. Rotation can expire the oldest archive.

## Pitfalls

- `maxsize` is evaluated when logrotate runs. `size` competes with the time rule. `rotate 7` retains seven archives regardless of elapsed days. Use unique suffixes if running repeatedly with `dateext`.
- The journal respects the tighter space constraint but only removes archived files. Another writer can consume the reserve. Alert on free space and isolate high-volume logs for a hard boundary.

## Result format and failure cases

See [references/background.md](references/background.md).

## Sources

- [logrotate directives and debug mode](https://man7.org/linux/man-pages/man8/logrotate.8.html)
- [nginx master signals](https://nginx.org/en/docs/control.html)
- [systemctl process selection](https://man7.org/linux/man-pages/man1/systemctl.1.html)
- [Journal storage limits](https://man7.org/linux/man-pages/man5/journald.conf.5.html)
- [nginx reopen command](https://nginx.org/en/docs/switches.html)
