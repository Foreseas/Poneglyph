---
name: write-cron-expressions-correctly
description: "use this when you write or review cron schedules (crontab, CI schedules, cloud schedulers) and need the five-field syntax, day-of-month/day-of-week OR rule, timezones, DST pitfalls, environment and logging. Not for systemd timers (see schedule-jobs-with-systemd-timers)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "cron, scheduling, crontab, automation, sysadmin"
  example-task: "Schedule a report on weekdays at 07:15 Berlin time and avoid double runs at DST change."
---
# Write cron expressions correctly

## When to use / not
- Use for Vixie/cronie and similar.
- Not for systemd.

## Steps
1. Fields: minute hour day-of-month month day-of-week.
2. 15 7 * * 1-5 = weekdays 07:15.
3. If both DOM and DOW are set, it runs when either matches.
4. Check your scheduler's dialect and DST rules: Vixie/cronie run in host local time (avoid 01:00–03:00 in DST zones or set `CRON_TZ=UTC` where supported), whereas **GitHub Actions `schedule.cron` defaults to UTC and also supports an explicit IANA `timezone` field**.
5. Redirect output (`>> /var/log/job.log 2>&1`); in traditional Vixie/cronie crontabs escape `%` as `\%` (not needed in GitHub Actions/YAML schedulers).
6. Prevent overlap with flock -n.

## Pitfalls
- % unescaped.
- Assuming every cron scheduler uses the same timezone/escaping dialect (GitHub Actions defaults to UTC and accepts an IANA `timezone` key, and does not treat `%` as newline).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
