---
name: migrate-cron-scripts-to-lockfile-guarded-runs
description: "use this when a recurring cron job can run longer than its schedule interval and risk overlapping instances corrupting files or exhausting CPU/DB connections, using atomic kernel locks (`flock`) and clean exit logging. Not for distributed multi-node leader election."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, cron, linux, flock, bash, reliability"
  example-task: "A 5-minute sync cron job occasionally takes 8 minutes and spawns a second overlapping copy that corrupts its state file; wrap it with `flock -n`."
---
# Guard cron scripts with flock lockfiles to prevent overlapping runs

## When to use / not
- Use on single-host Linux cron jobs or recurring shell scripts that must never run two copies concurrently.
- Not for multi-server distributed cron (use a database advisory lock or distributed coordinator) or migrating fully to systemd timers (see schedule-jobs-with-systemd-timers).

## Steps
1. **Never roll a naive `if [ -f /tmp/job.lock ]` check:** shell file-existence tests have race conditions and leave stale lockfiles behind after crashes or `SIGKILL`.
2. **Use kernel-managed `flock(1)` with an explicit contention exit code:** wrap the cron command as `flock -n -E 75 /run/lock/myjob/job.lock /usr/local/bin/myjob.sh` (or inside the script: `exec 9>/run/lock/myjob/job.lock; flock -n -E 75 9; rc=$?; [ "$rc" -eq 75 ] && exit 0; [ "$rc" -ne 0 ] && exit "$rc"`) so lock contention is handled cleanly while bad descriptors or permission errors propagate rather than exiting `0`.
3. **Handle contention and inherited descriptors carefully:** reserve a dedicated conflict code (`-E 75`) for `-n` or `-w <seconds>`, and close the lock FD in long-lived background child processes (`exec 9>&-` or `flock -o`) so inherited children do not hold the lock after the parent exits.
4. **Place lockfiles in a pre-provisioned private, non-world-writable directory** owned by the job's user (e.g., `/run/lock/<service>/` provisioned via `tmpfiles.d` or systemd `RuntimeDirectory=`, or `$XDG_RUNTIME_DIR`—never predictable names in shared `/tmp`).
5. **Add a wall-clock timeout** around the inner command (`timeout --kill-after=30s 240s /usr/local/bin/myjob.sh`) so a hung network call does not hold the lock forever and silently stall the job for days.
6. Test overlap behavior intentionally by launching two invocations in parallel and confirming the second exits cleanly while the first finishes intact.

## Pitfalls
- Deleting the lockfile inside an `EXIT` trap (`rm -f $LOCKFILE`)—creates a race condition where a second instance locks a newly created inode while the first is still running; leave the `flock` file in place!
- Omitting `timeout`, allowing a wedged process to hold the lock silently for weeks.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
