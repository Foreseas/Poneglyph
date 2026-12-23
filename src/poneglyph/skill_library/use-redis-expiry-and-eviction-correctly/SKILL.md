---
name: use-redis-expiry-and-eviction-correctly
description: "Use this when Redis is used as a cache or for sessions and keys disappear unexpectedly, memory fills up, or expirations cause load spikes. Covers maxmemory policies, TTL behavior on overwrite, volatile vs allkeys eviction, jittered TTLs against stampedes, big keys, and SCAN vs KEYS."
metadata:
  version: "1.0.1"
  tags: "redis, ttl, eviction, maxmemory-policy, cache, big-keys, expire"
  example-task: "Our Redis holds cache and sessions; at peak, sessions vanish and memory sits at 100%. Configure eviction and TTLs correctly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use redis expiry and eviction correctly

## Decision table

| Situation | Do |
| --- | --- |
| Pure cache | maxmemory-policy allkeys-lru or allkeys-lfu |
| Cache and data that must not be evicted on one instance | separate instances; volatile-* policies only evict keys with TTL |
| Many keys expiring together | add random jitter to TTLs |
| Find memory hogs | redis-cli --bigkeys / --memkeys, MEMORY USAGE key |

## Commands and code

```bash
redis-cli CONFIG SET maxmemory-policy allkeys-lfu
redis-cli INFO memory | grep -E 'used_memory_human|maxmemory_human|mem_fragmentation_ratio'
redis-cli --bigkeys
redis-cli --scan --pattern 'session:*' | head   # never KEYS in production
SET k v KEEPTTL  # 6.0+: keep existing TTL (EX and KEEPTTL are mutually exclusive)
```

## Pitfalls

- SET without EX/KEEPTTL removes an existing TTL; the key becomes permanent.
- noeviction (the default in many setups) makes writes fail with OOM errors when full.
- Deleting a huge key blocks the server; use UNLINK for async deletion.
- Lua or MULTI touching many keys in cluster mode needs hash tags {...} to land in one slot.
