---
name: rotate-logs-with-logrotate
description: "use this when application log files on a Linux server grow without bound and you need logrotate rules for size/time rotation, compression, retention and safe handling of open file handles. Not for centralized log shipping or journald-only systems."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "linux, logging, logrotate, sysadmin, disk-hygiene"
  example-task: "Rotate /var/log/myapp/*.log daily, keep 14 compressed copies and reopen logs without downtime."
---
# Rotate logs with logrotate

## When to use / not
- Use for file-based application logs.
- Not for log aggregation stacks.

## Steps
1. Create /etc/logrotate.d/myapp with the path glob and: daily (or maxsize 100M), rotate 14, compress, delaycompress, missingok, notifempty.
2. Make the app reopen its file: use `postrotate` with a reload signal (e.g. `systemctl kill -s HUP myapp.service`) **ONLY for applications documented to reopen log files on that signal** (otherwise `SIGHUP` can terminate the process!), or use `copytruncate` if it cannot reopen.
3. Keep permissions with create 0640 myapp adm.
4. If the directory is writable by a non-root user, add su myapp adm or logrotate refuses for safety.
5. Dry-run with `logrotate -d /etc/logrotate.d/myapp`, then test forced rotation (`logrotate -f`) on a **disposable test log/config** first so production logs are not rotated unexpectedly.
6. Check scheduling: systemctl status logrotate.timer and the state file /var/lib/logrotate/status.

## Pitfalls
- copytruncate on busy logs: lines written during copy are lost.
- No reopen after rotation: app keeps writing to the deleted file and disk fills anyway.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
