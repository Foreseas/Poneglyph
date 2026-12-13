# Design cache invalidation: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when adding a cache in front of a database or service, or when an
existing cache serves old data after writes, leaks data between users, or
floods its backing store when keys expire, are deleted, or the cache is
flushed or restarted. Inputs are the source of truth, the keys and values
derived from it, the read and write paths, request rates and recompute costs
of hot keys, and how much staleness each consumer can accept. Produce a key
design, a write-path invalidation rule, a miss-path protection, the bound on
staleness when something fails, and tests that force the dangerous
interleavings.

## Knowledge

A cache is a second copy of data with no transaction tying it to the source.
Every design answers three questions per class of key: how stale may a reader
see the value, for how long when invalidation fails, and who pays for a miss.
Some data must not be served stale for decisions at all (authorization,
balances, stock that is being reserved); for those the cache may be a hint,
but the decision re-reads or conditionally writes the source.

On writes, prefer deleting keys over setting them. Deletes are idempotent and
let the next reader fill the key from the committed state. A writer that sets
the new value races with other writers: two transactions commit A then B, but
their cache sets land B then A, and the cache holds A until the TTL expires.

Deleting after commit still has a race, the stale set: a reader misses, reads
the old row, stalls; the writer commits and deletes a key that is not there
yet; the reader then writes the old value into the cache. Deleting before the
write does not help, because a reader can refill the old value before the
commit. The structural fix is a conditional fill. Facebook's memcache gives
each miss a lease token bound to the key; a delete invalidates outstanding
tokens, and a set with an invalidated token is rejected, like load-link and
store-conditional. Without lease support, store a version (row version,
commit timestamp, change-log offset) with the value and only replace an entry
with a newer version, or delete again after a delay longer than a slow read
(double delete), which shrinks but does not close the window.

Invalidation must follow committed changes and must not be lost. A delete
issued by application code after commit disappears if the process dies in
between or the cache is briefly unreachable. Driving deletes from the
database commit log, change data capture, or a transactional outbox makes
them retryable; Facebook tails the MySQL commit log for this and batches the
deletes. The TTL is the backstop for every missed invalidation, so it is a
correctness parameter equal to the worst staleness you accept, not only a
memory setting.

Replicas reintroduce stale fills: a reader that misses and fills from a
lagging replica after a write to the primary caches the old row. Options are
reading the primary on misses shortly after a write (Facebook sets a remote
marker on write and sends misses for marked keys to the primary), routing a
user's own reads to the primary for a window after their write, or carrying a
minimum version and refusing older fills. Across regions or a cold cluster
filling from a warm one, Facebook briefly refuses sets after a delete
(a hold-off of about two seconds) so a late copy of the old value cannot
land.

One row usually feeds several keys: the entity, lists that contain it,
counts, rendered fragments, search results, CDN responses. Invalidation is
only complete when every derived key is covered, either by an explicit
mapping from entity to keys or tags, or by generation keys: put a counter in
the key prefix (for example a per-user or per-tenant generation) and bump it
to orphan a whole family, letting TTL or eviction remove the old entries.
Put a schema or format version in keys whose value shape changes, so old and
new code during a deploy do not read each other's entries.

Keys must include every input that changes the value: tenant, user or role,
locale, currency, permissions, feature flags, query parameters. A missing
dimension leaks one user's data to another and is a security bug, not a
staleness bug. Shared caches such as CDNs must not store personalised
responses unless the varying inputs are part of the key.

A stampede (thundering herd, dogpile) happens when a hot key expires or is
deleted and every concurrent reader misses and recomputes at once. Its size
is roughly request rate times recompute time, so a key read 2,000 times per
second that takes 200 ms to rebuild produces about 400 simultaneous rebuilds.
Defences, usually combined:

- Single-flight in each process: one load per key, other callers await the
  same result. This caps the herd at one load per process.
- A lease or short lock across processes: the first misser rebuilds, others
  wait briefly and re-read or take a stale value. Facebook issues a lease at
  most once per 10 seconds per key and reported peak database queries for
  herd-prone keys dropping from 17K/s to 1.3K/s. The lock must expire, its
  expiry must exceed the normal rebuild time, and a holder that dies must not
  block the key until a long timeout.
- Serve stale while revalidating: keep the old value past its logical expiry
  and return it while one caller refreshes; HTTP expresses this as
  `stale-while-revalidate` and `stale-if-error` (RFC 5861).
- Probabilistic early recomputation (XFetch, Vattani et al., VLDB 2015):
  store the value, the time its rebuild took (delta) and its expiry; each read
  recomputes early when `now - delta * beta * ln(random()) >= expiry`.
  Hotter and slower keys refresh earlier, no lock is needed, beta 1 is a good
  default. It does not protect cold misses or keys that were just deleted.
- Jitter TTLs and stagger warm-up so keys written together (after a deploy,
  flush or batch load) do not expire together.
- Cache negative results (not found, empty) with a short TTL so lookups for
  missing keys do not all reach the source.

Expiry bookkeeping has its own trap: a value's freshness dates from when its
source read began, but if the stored expiry is also counted from that moment
and the rebuild takes as long as the TTL, the entry is stored already
expired and every reader rebuilds again. Track the data's snapshot time for
staleness and the store time for expiry.

Losing the cache is a load event. A flush, a restart, a new key prefix after
a deploy, or a failed cache node sends the whole read load to the source.
Warm gradually, rate-limit fills, keep a fallback pool or local cache for a
failed node, and never let a cache outage retry-storm the database. A single
very hot key can exceed one cache node; replicate it or add a small local
cache with a short TTL.

The races above are written out as schedules, with test recipes and the
XFetch arithmetic, in [race schedules](race-schedules.md). Read it
when designing tests or when someone doubts that a window is real.

## Method

1. Inventory every cached value: source of truth, every key derived from each
   source row, the code paths that read, fill and write, and for hot keys the
   request rate and rebuild time.
2. Set a budget per key class: maximum staleness after a write, whether a
   user must read their own writes, the TTL that bounds a lost invalidation,
   and what happens when the cache is down. Exclude or verify-at-source the
   values used for authorization, money or reservations.
3. Design keys: include every input dimension, add a format version, and
   choose explicit mappings, tags or generation counters for families of
   derived keys.
4. Make the write path commit first, then delete (not set) all derived keys,
   driven from committed changes (outbox, change data capture or commit log)
   wherever a lost delete would exceed the budget. Keep the TTL as backstop.
5. Close the stale-set window: leases or conditional fills with versions; a
   delayed second delete only where the remaining window fits the budget.
   For replica reads, add primary reads after writes, markers or minimum
   versions.
6. Protect the miss path: single-flight in process, a lease, lock or
   serve-stale for keys whose herd would hurt, XFetch for expensive hot keys,
   jittered TTLs, negative caching, and a rate-limited warm-up after flushes.
7. Prove it with forced interleavings: pause a reader between source read
   and cache fill while a write commits; delete during a rebuild; expire a hot
   key under load and count source queries; kill a lock holder. Check that
   staleness stays within the budget and the source query rate stays bounded.
8. Observe it: hit ratio and miss rate per key class, rebuild duration,
   invalidation lag, and a sampled comparison of cached values against the
   source to catch silent staleness.

## Boundaries and failure modes

Common failures are setting the cache from writers, deleting before but not
after a write, invalidating only the entity key and forgetting lists and
aggregates, invalidating from application code that can crash after commit,
very long or missing TTLs, filling from lagging replicas, keys missing a
tenant or permission dimension, identical TTLs for keys written together,
locks without expiry or with expiry shorter than the rebuild, waiters that
spin on the lock, caching errors or timeouts as if they were values, and a
cache outage that sends unlimited load to the database.

A cache cannot make concurrent writes to the source correct; races on the
source itself belong to the database race conditions skill. Redelivered invalidation
messages must be harmless, which is the idempotency keys skill's domain.
Changing the shape of cached values across a deploy follows the live-schema
migration skill. Whether a cache is the right fix at all is a profiling
question: removing slow work beats caching it. Retry storms against a
recovering source belong to the backoff and timeout skill.

Completion means each key class has a stated staleness budget and TTL
backstop, keys include every varying input, writes delete all derived keys
from committed changes, stale sets and replica fills are blocked or bounded,
hot keys are protected against stampedes, and tests or load runs have forced
the stale-set, delete-during-rebuild and hot-key-expiry schedules.
