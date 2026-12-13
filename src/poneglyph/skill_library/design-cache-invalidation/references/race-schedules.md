# Race schedules for look-aside caches

Each schedule lists steps in real-time order. R is a reader that fills the
cache on a miss, W is a writer, C is the cache, DB is the source of truth.
Every one of them can be forced in a test by pausing a thread or request at
the marked step (a hook, a latch, a debugger breakpoint, or an injected sleep
around the database call).

## 1. Writers set the cache in the wrong order

1. W1 commits price = 10.
2. W2 commits price = 12.
3. W2 sets C[price] = 12.
4. W1 sets C[price] = 10.   <- pause W1 between commit and set

Result: the cache holds 10 until its TTL expires, although the database holds
12. Fix: writers delete instead of setting; the next reader fills from the
committed state.

## 2. Stale set after delete (delete after commit)

1. R misses C[price].
2. R reads price = 10 from DB.   <- pause R here
3. W commits price = 12.
4. W deletes C[price] (nothing is cached yet).
5. R sets C[price] = 10.

Result: stale until TTL. Fixes:

- Lease: at step 1 the cache hands R a token for the key. Step 4 invalidates
  it, so the set at step 5 is rejected.
- Version: R stores (10, version 7). Writers delete, and fills use a
  conditional write that only replaces an absent or older version. This
  needs the delete to leave a tombstone with version 8 (or the fill to check
  the source version again), otherwise step 5 still lands on an empty key.
- Double delete: W deletes again after a delay longer than a slow read. The
  window shrinks to reads slower than the delay; it does not close.

## 3. Delete before write does not help

1. W deletes C[price].
2. R misses, reads price = 10 from DB, sets C[price] = 10.
3. W commits price = 12.

Result: stale until TTL. Deleting before the write only matters when combined
with a delete after the commit.

## 4. Lost invalidation

1. W commits price = 12.
2. W's process crashes, or the cache times out, before the delete.

Result: stale until TTL, with no error anywhere. Fix: emit the delete from the
commit log, change data capture, or a transactional outbox row written in the
same transaction, and retry it until acknowledged. Deletes are idempotent, so
redelivery is safe.

## 5. Fill from a lagging replica

1. W commits price = 12 on the primary and deletes C[price].
2. R misses and reads the replica, which has not applied the commit yet:
   price = 10.
3. R sets C[price] = 10.

Result: stale until TTL even though every step was in the right order. Fixes:
on write set a short-lived marker for the key, and send misses for marked
keys to the primary; or route the writing user's reads to the primary for a
window; or fill only values whose version is at least the version the writer
published.

## 6. Cold cluster fills from a warm cluster

1. W commits and deletes the key in the cold cluster.
2. A reader in the cold cluster misses and copies the old value from a warm
   cluster whose delete has not arrived yet.

Fix: after a delete, the cold cluster refuses sets for that key for a short
hold-off longer than invalidation propagation (Facebook used about two
seconds).

## 7. Stampede on expiry or delete

With request rate r per second and rebuild time d seconds, about r * d
requests miss during one rebuild. At r = 2,000 and d = 0.2 that is about 400
concurrent rebuilds of the same value. Test: hold a hot key under steady load,
expire it, and count source queries for that key during the next second; a
protected design shows one per process (single-flight) or one in total
(lease).

## 8. Lock or lease expires during the rebuild

1. R1 takes the rebuild lock with a 1 s expiry.
2. The rebuild takes 3 s.
3. The lock expires; R2 takes it and starts a second rebuild; waiters that
   time out rebuild too.

Result: the herd returns exactly when the source is slow, which is when it
hurts. Fix: lock expiry above the normal rebuild time with headroom, waiters
that return a stale value or fail fast instead of rebuilding, and a fencing
check (lease token) so a late R1 cannot overwrite R2's newer result.

## XFetch arithmetic

A read at time t before expiry triggers an early rebuild with probability
exp(-t / (delta * beta)), derived from the rule
`now - delta * beta * ln(random()) >= expiry`. With delta = 0.2 s and
beta = 1:

| seconds before expiry | probability per read | triggers per second at 2,000 reads/s |
|---|---|---|
| 2.0 | 0.0000454 | about 0.09 |
| 1.5 | 0.000553 | about 1.1 |
| 1.0 | 0.00674 | about 13 |
| 0.5 | 0.0821 | about 164 |

So a key this hot is typically refreshed one to two seconds early by one or
two requests, and the refresh resets the expiry before the probability grows.
Hotter keys refresh earlier; colder keys rarely refresh early and mostly hit
the normal expiry, where few readers compete anyway. Beta above 1 refreshes
earlier, below 1 later. Clamp the random draw away from zero so a single
extreme draw cannot trigger a refresh far ahead of expiry, and keep a hard
TTL slightly beyond the logical expiry as a backstop.
