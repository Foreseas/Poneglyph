---
name: implement-bloom-filters-to-skip-negative-db-lookups
description: "use this when a read-heavy service wastes database/disk I/O on frequent lookups for keys that do NOT exist (cache penetration, blocklist checks, username checks) and you want a memory-compact Bloom filter to reject guaranteed misses in O(k) time. Not when deletions or zero false positives are required without a DB fallback."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, algorithms, caching, performance, data-structures"
  example-task: "Size a 10-million-item Bloom filter at 1 % false-positive rate (~11.4 MiB RAM, 7 hashes) in front of a user-lookup store to block ~99 % of miss queries."
---
# Implement Bloom filters to skip negative DB lookups

## When to use / not
- Use in front of expensive DB/disk/RPC lookups where a high fraction of queries ask for non-existent keys and a small configurable false-positive rate (1 % -> falls through to DB) is acceptable.
- Never treat a Bloom filter 'maybe present' result as authoritative truth without checking the backing store, and never use a standard Bloom filter when frequent item deletions are required (use a Counting Bloom filter, Cuckoo filter, or periodic rebuild instead).

## Steps
1. **Confirm the workload has high negative-lookup ratio and bounded cardinality:** Bloom filters shine when >=20–50 % of queries miss and you can estimate maximum expected item count `n`.
2. **Size bit array `m` and hash count `k` mathematically for target false-positive rate `p`:** compute `m = -(n * ln(p)) / (ln(2)^2)` (~9.6 bits/item for `p = 1%`, ~14.4 bits/item for `p = 0.1%`) and optimal hash count `k = (m / n) * ln(2)` (~7 hashes for 1 %, ~10 for 0.1 %)—never guess `m` too small or false positives explode toward 100 %.
3. **Use double hashing (`h1(x) + i * h2(x) mod m`) with fast non-cryptographic hashes:** compute two independent 64-bit base hashes (e.g., MurmurHash3/xxHash/SipHash) to derive all `k` bit positions in `O(k)` CPU without running `k` separate hash functions.
4. **Wire the lookup path with strict zero-false-negative semantics:** on read, if ANY of the `k` bits is `0`, return `NOT_FOUND` immediately; if all `k` bits are `1` (or if filter replication lags behind writes), query the authoritative cache/DB directly; on every DB `INSERT`, set the `k` bits synchronously/atomically before exposing the new key.
5. **Plan for growth and safe rebuilds (avoid saturation):** monitor fill ratio (`popcount / m`); before saturation (~50–60 %), build a new larger filter from a DB snapshot, dual-write or replay all concurrent inserts into it, and ONLY THEN atomically swap it into the read path.

## Pitfalls
- Forgetting to update the Bloom filter when new rows are inserted into the database, causing catastrophic **false negatives** (valid records invisible to callers).
- Letting item count grow 3x past planned `n` without resizing, saturating the bitset to all `1`s so it stops filtering misses.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
