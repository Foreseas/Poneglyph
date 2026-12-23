---
name: run-scheduled-jobs-safely
description: "Use this when writing, moving or debugging a scheduled job: crontab entries, Kubernetes CronJobs, in-process schedulers on several replicas, nightly billing, cleanup or report jobs. Covers duplicate runs from several hosts, overlap locking, at-least-once CronJob semantics, missed runs and catch-up by period key, daylight saving gaps and repeats, the day-of-month OR day-of-week trap, the cron environment, timeouts, and heartbeat monitoring that alerts when a job did not run."
metadata:
  version: "0.1.0"
  tags: "cron, crontab, cronjob, kubernetes-cronjob, scheduler, scheduled-job, nightly-job, batch-job, concurrencypolicy, startingdeadlineseconds, overlap, flock, dst, daylight-saving, idempotent-job, missed-run, catch-up, heartbeat, dead-mans-switch"
  requires: "code-reading"
  example-task: "A nightly billing crontab runs on two servers at 02:00 Europe/Berlin and bills now minus 24 hours; customers were billed twice once and one March day was never billed. Redesign it as a Kubernetes CronJob."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  sources: "Kubernetes CronJob docs (concurrencyPolicy, startingDeadlineSeconds, timeZone, idempotency note), crontab(5) man page (day-of-month/day-of-week rule, percent sign), cronie DST handling"
  not-checked: "systemd timers in depth; cloud scheduler products"
---

# Run scheduled jobs safely

Inputs: what the job processes, how long it runs (p99), where it is scheduled
(crontab, CronJob, app scheduler, cloud scheduler), how many hosts or replicas
carry the schedule, and the business time zone. Output: one runner, a period
key, idempotent writes, a schedule in an explicit zone, and absence alerting.

## Decision table

| Problem | Fix |
| --- | --- |
| Same crontab on several hosts, or a scheduler inside every replica | One scheduler (CronJob, leader election, external scheduler) AND idempotent work |
| Run longer than the interval | Lock (`flock -n` on one host, `concurrencyPolicy: Forbid` in Kubernetes) plus a hard timeout |
| Missed runs (downtime, deploy) | Process by period key or watermark and catch up, never "now minus 24 h" |
| Local-time schedule near 01:00-03:00 | Schedule in UTC or set `timeZone` and avoid the DST window |

## Rules

- Kubernetes CronJob can create two Jobs or none for a schedule, so jobs must be idempotent; the at-least-once guarantee holds only with `concurrencyPolicy: Allow` and `startingDeadlineSeconds` unset or large. `Forbid` reduces overlap but can skip runs.
- Key the work by the business period it covers (billing date 2026-03-29 in Europe/Berlin), record `(job, period)` in a table with a unique constraint, and claim it atomically with a status (running, done, failed, abandoned): resume a failed or abandoned period after a lease expires, and fence writes so a previous runner that wakes late cannot commit. Write side effects (charges, emails) with idempotency keys derived from job, period, operation and item or customer, and store completion yourself: providers drop keys after a while (Stripe after 24 hours).
- "Yesterday" is a calendar date in the business zone, not `now - 24h`: DST days have 23 or 25 hours, and a delayed start shifts a rolling window.
- DST in local-time cron: a time inside the spring gap does not exist and a time in the autumn repeat exists twice; Vixie-derived cron (cronie) runs a fixed-time job from the skipped hour right after the jump and only once in the repeated hour; other schedulers skip or double. UTC schedules avoid the question.
- Kubernetes: `spec.timeZone` (stable since 1.27) instead of `CRON_TZ` in the schedule; set `startingDeadlineSeconds` (at least 10 s; smaller values can prevent scheduling) so a controller outage does not start a stale run; with more than 100 missed schedules it logs a `TooManyMissedTimes` warning and still starts only the most recent one, so earlier periods stay unprocessed: reconcile them by period. Job-level deadlines and retry limits belong under `.spec.jobTemplate.spec`.
- Set `activeDeadlineSeconds` and `backoffLimit` explicitly; a retried Job reruns the whole script, so every step must be safe to repeat.
- crontab: if both day-of-month and day-of-week are restricted, the job runs when EITHER matches (`0 0 13 * 5` is every 13th and every Friday). `%` must be escaped as `\%`. PATH is minimal and no profile is loaded: use absolute paths and set variables in the entry or script.
- Spread many hosts with a random delay; never let a fleet hit one API at :00.

## Monitoring

- Heartbeat at the end of a successful run (dead man's switch: an external check alerts when no ping arrives within interval + grace), and also track the latest completed business period, since recent successful runs can hide an older unprocessed period. Failure alerts alone miss jobs that never start.
- Log job, period, start, end, counts and exit status; keep stdout and stderr from the scheduler, not lost mail.

## Verify

- Start the job twice at once for the same period: one run does the work, one skips.
- Simulate a missed day: the next run processes both periods once.
- Run the period calculation for the spring and autumn DST dates in the business zone.

## Pitfalls

- High availability by copying the crontab to a second server.
- `flock` on a network filesystem or in a container that does not share the lock file.
- Treating a non-zero exit as the only failure signal; a hung job never exits.
