---
name: schedule-jobs-with-systemd-timers
description: "use this when you want to replace or avoid cron with systemd timers on Linux: writing the .service and .timer pair, OnCalendar syntax, Persistent catch-up, randomized delay, logging and testing. Not for Kubernetes CronJobs or Windows Task Scheduler."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "linux, systemd, scheduling, timers, sysadmin"
  example-task: "Run a backup script every night at 02:30 with catch-up after downtime and logs in journald."
---
# Schedule jobs with systemd timers

## When to use / not
- Use for Linux hosts with systemd.
- Not for container schedulers or long-running daemons (see write-systemd-services).

## Steps
1. Write backup.service with [Service] Type=oneshot and ExecStart=/usr/local/bin/backup.sh (absolute paths).
2. Write backup.timer: [Timer] OnCalendar=*-*-* 02:30:00, Persistent=true, RandomizedDelaySec=10m; [Install] WantedBy=timers.target.
3. Validate: systemd-analyze calendar '*-*-* 02:30:00' shows the next elapse time.
4. Reload systemd after creating or editing unit files (`systemctl daemon-reload`), then enable the timer (not the static `.service`, which intentionally has no `[Install]` section): `systemctl enable --now backup.timer`; check with `systemctl list-timers`.
5. Test once with systemctl start backup.service and read journalctl -u backup.service.
6. For user jobs use systemctl --user and loginctl enable-linger <user> so they run without login.

## Pitfalls
- Enabling the .service instead of the .timer: runs once at boot only.
- Expecting the interactive PATH and env: set Environment= explicitly.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
