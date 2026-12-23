---
name: write-systemd-services
description: "Use this when running an app as a systemd service or timer on Linux. Covers unit types (simple, exec, notify, forking), Restart policies and start limits, environment files, running as a dedicated user, sandboxing directives, journald logging, timers instead of cron, and reloading units."
metadata:
  version: "1.0.0"
  tags: "systemd, systemd-service, systemd-timer, journald, linux, unit-file, hardening"
  example-task: "Run our Python worker as a systemd service that restarts on failure, runs as an unprivileged user, and a nightly cleanup via a timer."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write systemd services

## Decision table

| Situation | Do |
| --- | --- |
| Long-running process in foreground | Type=simple or exec (exec reports failures to start correctly) |
| Restart on crash | Restart=on-failure, RestartSec=5, StartLimitIntervalSec/StartLimitBurst |
| Least privilege | User= or DynamicUser=yes, NoNewPrivileges, ProtectSystem=strict, ReadWritePaths |
| Scheduled job | .timer with OnCalendar and Persistent=true |

## Commands and code

```ini
[Unit]
Description=Acme worker
After=network-online.target
Wants=network-online.target
[Service]
Type=exec
User=acme
EnvironmentFile=/etc/acme/worker.env
ExecStart=/opt/acme/venv/bin/python -m worker
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/acme
[Install]
WantedBy=multi-user.target
```

## Pitfalls

- After editing units run systemctl daemon-reload, otherwise the old definition stays active.
- Restart=always with a crash loop hits the start limit and the unit stops trying; check systemctl status and reset-failed.
- Services do not get your shell PATH or environment; use absolute paths and EnvironmentFile.
- Use systemd-analyze security <unit> to see which hardening options are missing.
