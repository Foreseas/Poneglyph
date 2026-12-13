---
name: design-cache-invalidation
description: "Add or repair a look-aside cache so readers see bounded staleness and the backing store survives expiry: delete derived keys from committed changes, block stale sets with leases or versions, handle replica lag, and prevent stampedes with single-flight, probabilistic early refresh, serve-stale and TTL jitter. Use when users see old data after updates, a hot key expiry spikes the database, or when caching GET responses, reviewing Redis or Memcached caching, CDN purges or HTTP cache headers on responses. Gives the rules models usually miss: delete instead of set on write, the read-miss stale-set race, invalidation lost between commit and delete, caches refilled from lagging replicas, TTL as a correctness parameter, negative caching, why delayed double delete is not a fix."
metadata:
  version: "1.0.1"
  tags: "caching, cache, cache-aside, look-aside, invalidation, cache-invalidation, stale-data, stale-cache, stale-set, cache-stampede, stampede, thundering-herd, dogpile, hot-key, lease, single-flight, request-coalescing, xfetch, early-expiration, ttl, jitter, stale-while-revalidate, negative-caching, read-after-write, replication-lag, redis, memcached, cdn, cache-key, redis, memcached, lease, xfetch, stale-while-revalidate, negative-caching, cdn-purge"
  requires: "code-reading, test-execution"
  example-task: "Since we put Redis in front of the products table some customers see the old price for hours, and every time the homepage key expires the database jumps to full CPU."
  resources: "references/race-schedules.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (Facebook memcache leases, XFetch VLDB 2015, RFC 5861); Redis command semantics from general knowledge, not re-read in this pass"
  not-checked: "CDN-specific purge APIs"
---

# Design cache invalidation

Inputs: what is cached (keys and every key derived from a row), read and
write paths, the source of truth and its replicas, acceptable staleness per
data type, hot keys with request rate and rebuild cost. Output: key and TTL
plan, invalidation path, race protections, stampede protections, tests.

## Decision rules

- On write, delete the cache key; do not set the new value from the writer. Two concurrent writers setting values can leave the older one cached forever.
- Read-miss race: reader misses, reads the old row, writer commits and deletes, reader then sets the old value. Block it with a lease or version: the setter must present a token issued at miss time (Facebook leases), or use compare-and-set on a version stored with the value.
- Invalidate from committed changes only, and make it durable: after-commit deletes in app code are lost when the process dies or the cache is briefly down. Drive deletes from CDC (for example Debezium) or a transactional outbox with retries.
- Never refill a cache from a lagging replica right after an invalidation; read the primary on miss for recently written keys, or include the commit position in the version.
- Delete every derived key (lists, counts, search pages, per-user views); keep a mapping from entity to derived keys or use versioned namespaces (bump a generation number instead of enumerating keys).
- TTL is the backstop for missed invalidations, so set it to the worst staleness you accept, plus random jitter (for example 10 percent) so keys written together do not expire together.
- Stampede on hot keys: single-flight per process, plus a short cross-process lease or lock with an expiry above normal rebuild time, plus serve-stale while one caller refreshes; optionally XFetch early recomputation using stored rebuild time.
- Cache misses for absent rows briefly (negative caching, short TTL) or scans for random ids hit the database every time; invalidate negatives on insert.
- "Delayed double delete" (delete, sleep, delete again) narrows a race without closing it; use leases or versions.
- HTTP and CDN: `Cache-Control: max-age, stale-while-revalidate, stale-if-error` (RFC 5861); purge by tag or surrogate key where the CDN supports it rather than by URL lists.

## Method

1. Map every cached key to its source rows and derived keys; set staleness budgets.
2. Choose look-aside with delete-on-write; add lease or version protection on set.
3. Wire durable invalidation from commits (CDC or outbox); define TTLs with jitter.
4. Add stampede protection on keys whose rate times rebuild time exceeds a few concurrent rebuilds.
5. Test with forced schedules from [race schedules](references/race-schedules.md): read-miss versus write, cache down during invalidation, replica lag, hot key expiry under load.

Background and numbers: [background](references/background.md).

## Boundaries

Read-your-writes guarantees: read-after-write skill. Event publishing:
transactional outbox skill. CDC pipelines: change data capture skill. Done
when staleness is bounded by design, races are closed by leases or
versions, and a hot key expiry does not spike the store.
