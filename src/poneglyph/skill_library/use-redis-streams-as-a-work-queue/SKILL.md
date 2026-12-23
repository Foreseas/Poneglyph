---
name: use-redis-streams-as-a-work-queue
description: "Use this when using Redis for background jobs or event fan-out with lists or streams. Covers why LPUSH/BRPOP loses jobs on crash, streams with consumer groups, XACK, pending entries and XAUTOCLAIM for crashed consumers, trimming with MAXLEN, and dead-lettering by delivery count."
metadata:
  version: "1.0.1"
  tags: "redis-streams, consumer-groups, xautoclaim, work-queue, xack, job-queue, redis"
  example-task: "Jobs disappear when a worker crashes mid-processing with our BRPOP queue. Move to Redis Streams with crash recovery."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use redis streams as a work queue

## Decision table

| Situation | Do |
| --- | --- |
| At-least-once processing | XADD + XREADGROUP + XACK after success |
| Crashed consumer left messages pending | XAUTOCLAIM entries idle longer than the job timeout (6.2+) |
| Poison messages | check delivery count from XPENDING, move to a dead-letter stream after N tries |
| Unbounded growth | XADD MAXLEN ~ N or XTRIM MINID |

## Commands and code

```bash
XGROUP CREATE jobs workers $ MKSTREAM
XADD jobs MAXLEN ~ 1000000 * type email to u1
XREADGROUP GROUP workers w1 COUNT 10 BLOCK 5000 STREAMS jobs >
XACK jobs workers 1700000000000-0
XAUTOCLAIM jobs workers w2 300000 0-0 COUNT 50
XPENDING jobs workers - + 10
```

## Pitfalls

- Reading with ID 0 instead of > returns the consumer's own pending messages; use it on startup to resume.
- Trimming can delete messages still pending in a group; size MAXLEN with margin.
- Redis persistence settings decide loss on crash; with no AOF a restart restores only the last RDB snapshot (if any) and loses newer entries.
- Handlers must be idempotent; claims and retries deliver twice.
