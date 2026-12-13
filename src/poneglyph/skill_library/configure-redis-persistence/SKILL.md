---
name: configure-redis-persistence
description: "use this when setting Redis RDB snapshots, append-only files or per-write durability. Convert a live RDB deployment safely, budget rewrite headroom and prove restart recovery with WAITAOF and a restore drill."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "redis-persistence, rdb, aof, fsync, recovery"
  example-task: "Which settings let us acknowledge orders only after local persistence while keeping hourly recovery copies?"
---

# Configure Redis persistence

## When to use

Translate allowable loss into acknowledged writes and time. Separate process restart, power loss, volume loss and accidental deletion. Use a durable system of record if losing the entire node is unacceptable.

## Prerequisites

Assume standalone Redis 7.2 with a persistent writable volume, protected redis-cli session and configuration privileges. Check actual settings. Managed deployments may require a parameter group.

## Decision table

| Situation | Action |
| --- | --- |
| Rebuildable cache | Persistence can be disabled deliberately. Verify cold-start load and upstream capacity first. |
| Snapshot loss window acceptable | Use RDB. `save 900 1` requests a checkpoint after 900 seconds and at least one change. Completion and failures affect actual age. |
| Roughly a second of loss tolerable | Enable AOF with `appendfsync everysec`, the default fsync policy. Delayed I/O can extend the window. |
| Acknowledgment requires local fsync | Measure `appendfsync always` latency or gate selected writes with `WAITAOF` on Redis 7.2+. |

## Steps / commands

1. Inspect runtime values and previous persistence status in one authenticated redis-cli session.

```text
CONFIG GET save appendonly appendfsync dir dbfilename appenddirname no-appendfsync-on-rewrite
INFO persistence
INFO memory
LASTSAVE
```

2. Check free disk for the old and rewritten files plus new writes. Budget copy-on-write memory under peak churn. Take an independent backup. Run `BGSAVE` if needed and wait for completion, advancing `LASTSAVE` and `rdb_last_bgsave_status:ok`.
3. For an RDB-only live conversion, keep snapshots on. For a roughly one-second loss target, set the fsync policy and enable AOF on the running instance.

```text
CONFIG SET appendfsync everysec
CONFIG SET appendonly yes
INFO persistence
```

4. Require `aof_enabled:1`, both `aof_rewrite_in_progress` and `aof_rewrite_scheduled` at zero, and `ok` for `aof_last_bgrewrite_status` and `aof_last_write_status`. Persist the config with `CONFIG REWRITE` when Redis owns a writable config file or update its deployment configuration.
5. On a disposable instance, issue these on the **same connection**, outside MULTI. Check the write response and require local count 1 before acknowledging.

```text
SET durability:probe v1
WAITAOF 1 0 2000
```

6. Restore an independent point-in-time volume copy into isolation. Redis 7+ stores a multipart AOF. Preserve the entire `appenddirname` including its manifest, base and increments together. For hourly recovery points, schedule and verify a completed off-volume backup each hour.

## Pitfalls

- Restarting with newly edited `appendonly yes` before building a live AOF can load an empty dataset. When both forms are enabled, startup favors AOF.
- `appendfsync no` delegates flushing to the OS. Skipping fsync during rewrites weakens durability. Local fsync cannot protect a lost disk or an unwanted deletion.

## Result format

Return the loss budget, effective config after restart, snapshot age, rewrite time and restore duration. Verify the probe, sampled values, TTLs and key counts against the backup time. Test crash recovery only on a disposable clone.

## Failure cases

- A timeout with a short WAITAOF count leaves the write outcome uncertain. Reconcile by idempotency key before retrying.
- If rewrite fails or AOF appears corrupt, preserve all parts and logs, fix disk or permissions and assess a copy. **Destructive** repair may discard the entire tail. Compare with a known-good restore first.

## Sources

- [Redis persistence, conversion and backups](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
- [INFO persistence fields](https://redis.io/docs/latest/commands/info/)
- [WAITAOF since 7.2](https://redis.io/docs/latest/commands/waitaof/)
- [CONFIG REWRITE](https://redis.io/docs/latest/commands/config-rewrite/)
- [Redis 7.2 configuration](https://raw.githubusercontent.com/redis/redis/7.2/redis.conf)
