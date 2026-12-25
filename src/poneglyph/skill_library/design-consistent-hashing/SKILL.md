---
name: design-consistent-hashing
description: "Choose a key-to-node placement so resizing a pool of shards, memcached nodes, or L4 backends moves ~1/N of keys instead of the ~N/(N+1) that hash-mod-N reshuffles. Covers the Karger hash ring with virtual nodes (per-node share std/mean ≈ 1/sqrt(vnodes): ~100% at 1, ~10% at 100, ~3% at 1000), rendezvous / highest-random-weight hashing (O(N) per lookup, weighted score -w/ln(u)), Lamping-Veach jump consistent hash (no memory, < ln(n)+1 steps, buckets numbered 0..n-1 so only the last one can be removed), consistent hashing with bounded loads (cap ceil(c*m/n), HAProxy hash-balance-factor, Vimeo c=1.25), Maglev lookup tables (near-perfect balance, slightly more than minimal disruption), Dynamo preference lists of distinct physical nodes, weighted nodes, hot keys, client membership disagreement, and process-seeded hashes. Not entry staleness, lock leases, or admission throttling. Python lab 21/21."
metadata:
  version: "1.0.3"
  tags: "consistent-hashing, hash-ring, ring-hashing, virtual-nodes, vnodes, rendezvous-hashing, highest-random-weight, HRW, jump-consistent-hash, jump-hash, maglev-hashing, bounded-loads, hash-balance-factor, ketama, shard-placement, key-remapping, modulo-hashing, hash-mod-n, resharding, rebalancing, partitioning, token-ring, num_tokens, preference-list, sticky-routing, weighted-nodes, hot-key, Karger, lamping-veach, Dynamo"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Adding an 11th memcached node with hash(key) % N invalidated ~90% of cached keys; replace it with a placement that moves only ~1/11 of keys, keeps per-node load within ~10%, supports weighted nodes, and prove key movement and balance in a test."
  resources: "references/consistent-hashing-tables.md"
---

# Design consistent hashing

Use when keys (cache entries, user ids, partitions, connections) must map to a
**changing set of nodes** — shards, memcached / Redis nodes, stateful workers,
L4 load-balancer backends — and a membership change must not remap most keys.
Inputs are: how often nodes join / leave and whether arbitrary nodes can die,
key count per node (m/n), whether nodes have different capacities, lookup cost
budget (per request vs table rebuild), whether every client sees the same
membership, replication factor, and how skewed per-key traffic is. Produce: the
placement algorithm and its parameters (vnode count, table size, balance factor,
weights), the stable hash, the replica-selection rule, the resize / failure
procedure, and tests that measure keys moved and per-node load.

**Cross-skill ownership.** Deciding when a cached value is stale, TTLs,
stampedes and invalidation fan-out are `design-cache-invalidation`. Leases and
fencing for a single owner are `design-distributed-locks`. Per-client admission
and shedding are `design-rate-limits`. Isolating pools per dependency is
`design-bulkheads`. **This skill owns *which node* a key lands on** and how much
movement and imbalance a membership change causes. Moving the data itself
during a reshard (dual-write, backfill, cut-over) borrows from
`migrate-live-schemas`.

## Knowledge that changes decisions

- **hash(key) mod N is not consistent.** Going from N to N+1 nodes changes the
  bucket of a key unless both residues agree: ~N/(N+1) of keys move (lab 1:
  10→11 nodes moves 90.9%). Two clients that disagree on N by one node misroute
  ~90% of keys (lab 19). Consistent schemes move only the new node's share,
  ~1/(N+1), and only *to* the new node (monotonicity; lab 2, 7, 12).
- **Ring (Karger et al. 1997).** Hash nodes and keys onto a circle; a key belongs
  to the first node point clockwise. Removing a node moves only its keys (lab 3).
  With one point per node, arc sizes vary wildly: share std/mean ≈ 1.0 and the
  biggest of 100 nodes owns ~5.6× the average (lab 4–5). Each node's arc goes
  to a single successor on failure, so that neighbour doubles its load (lab 6).
- **Virtual nodes fix balance at memory cost.** k points per node gives share
  std/mean ≈ 1/sqrt(k): measured 1.01 / 0.31 / 0.10 / 0.030 for k = 1 / 10 /
  100 / 1000, matching Lamping-Veach's 0.998 / 0.315 / 0.0997 / 0.0316 (lab 4).
  Max/avg for 100 nodes: 5.61 → 1.83 → 1.27 → 1.09 (lab 5). With 100 vnodes a
  removed node's keys spread over ~40 of 49 survivors instead of one (lab 6).
  Ketama (libketama) uses 160 points per server. Weights = vnode counts
  proportional to capacity (lab 21). More vnodes cost memory, rebuild time and,
  in replicated stores, more peers per node: Cassandra 4.0 lowered `num_tokens`
  from 256 to 16 and added `allocate_tokens_for_local_replication_factor` so
  tokens are allocated for balance rather than randomly (CASSANDRA-13701).
- **Rendezvous / HRW (Thaler & Ravishankar).** Score every node with
  h(key, node); the highest wins. No ring, no vnodes, balance like a random
  assignment (lab 9), removal spreads keys over all survivors (lab 8), and the
  top-r scores give r distinct replicas for free. Cost is O(N) hashes per
  lookup — fine for tens to low hundreds of nodes, otherwise cache the result
  or use a skeleton / tree variant. Weighted HRW: score = -w / ln(u) with
  u = h(key, node) mapped to (0,1) gives shares exactly ∝ w (lab 10), and
  raising one weight moves keys only *to* that node (lab 11); Ceph CRUSH straw2
  uses the same logarithmic draw.
- **Jump consistent hash (Lamping & Veach 2014).** ~5 lines, zero memory,
  expected < ln(n)+1 loop iterations (lab 13: 7.5 at n=1000), essentially
  perfect balance (paper std error 7.6e-9 of key space), and growing n→n+1 moves
  exactly 1/(n+1) to the new bucket (lab 12). The catch: buckets are the
  integers 0..n-1. Only the last bucket can be removed. Dropping bucket 3 of 10
  by renumbering the survivors moves 69% of keys; mapping the last bucket into
  the dead slot moves ~19% (lab 14). Fit: sharded storage whose shards are
  replicated and are added by capacity planning, not caches whose arbitrary
  members die. The input key must already be a well-mixed 64-bit hash.
- **Bounded loads (Mirrokni, Thorup, Zadimoghaddam 2016).** Plain ring or HRW
  is only as balanced as random assignment; at m≈n the fullest node holds
  Θ(log n / log log n) keys. Give every node capacity ceil(c·m/n) and forward a
  key clockwise to the first non-full node. Expected extra moves per update are
  O(1/ε²) for c = 1+ε ≤ 2. Lab 15: 1000 keys on 100 single-point nodes —
  plain max 36 (avg 10), bounded c=1.25 max 13 = cap. HAProxy ships it as
  `hash-balance-factor` (percent, 125–200 typical) over live connection counts;
  Vimeo used c = 1.25 and cut shared cache bandwidth ~8×. Placement now depends
  on current load, so it suits request routing, not durable data placement.
- **Maglev (Eisenbud et al., NSDI 2016).** Each backend gets a permutation of a
  prime-size table M (offset = h1 mod M, skip = h2 mod (M-1) + 1); backends
  take turns claiming their next free slot. Every backend gets floor or ceil of
  M/N entries (lab 16: 655 or 656 of 65537), O(1) lookups. It trades minimal
  disruption for balance: removing 1 of 100 backends changed 1.6% of entries
  vs the 1.0% minimum (lab 16). Paper: Karger / Rendezvous needed 29.7% /
  49.5% overprovisioning at M = 65537 vs ~0 for Maglev; Google uses
  M = 65537 by default and keeps connection tracking as the first defence.
- **Replicas need distinct physical nodes.** Walking the next 3 ring points
  with 100 vnodes lands two replicas on the same machine for 31% of keys (lab
  18). Dynamo's preference list skips positions until it has N distinct
  physical nodes (and racks / zones in practice).
- **Consistent hashing does not split one hot key.** A key carrying 10% of
  traffic puts its node at ~11× average load regardless of 1000 vnodes (lab
  17). Fix with key-level replication / read fan-out, key splitting with
  suffixes, a local L1, or bounded-load routing — not more vnodes.
- **The hash must be stable across processes, languages and versions.**
  Python `hash(str)` is seeded per process (lab 20: same key → 5 different
  buckets across 5 seeds); Java `String.hashCode` is poorly mixed. Use a specified hash
  (xxHash, Murmur3, SipHash with a fixed key, MD5 for Ketama compatibility) and
  pin the exact byte encoding of keys and node ids across all clients.
- **Measured lab (Python 3.13.5, numpy, the author's own, files not included):
  21/21** — mod-N reshuffle, ring add/remove, vnode variance, HRW and weighted
  HRW, jump correctness / removal cost, bounded loads, Maglev balance and
  disruption, hot key, replica distinctness, membership disagreement, unstable
  hashes.

## Method

1. Classify the pool: **arbitrary node failure** (caches, stateless backends)
   vs **numbered shards that only grow / shrink at the end** (replicated
   storage). Arbitrary removal rules out bare jump hash.
2. Pick the algorithm (decision table in the reference): HRW for small N or
   when distinct top-r replicas matter; ring + vnodes for large N with
   O(log) lookup; jump hash for numbered shards; Maglev for packet-rate
   lookups where balance beats minimal disruption; bounded loads on top of a
   ring when per-node load must be capped.
3. Fix a **stable, specified hash** and canonical key / node-id encoding;
   document it as part of the wire contract.
4. Size balance knobs from the math, not folklore: vnodes k for target share
   deviation ≈ 1/sqrt(k); Maglev M prime and ≫ N (paper: 65537 entries
   for ~1000 backends); bounded-load c from
   1.25 to 2.
5. Express **capacity as weights** (vnode count, HRW weight, HAProxy weight),
   never by duplicating node ids by hand.
6. Pick replicas as **distinct physical nodes / failure domains** along the
   ring or by HRW rank.
7. Make **membership one versioned view** (config service, gossip with
   versions) so clients agree; log the view version on each routing decision.
8. Plan resize: compute the moved key set before switching, warm or stream it,
   and cap concurrent movement; add nodes one at a time or in planned batches.
9. Handle **hot keys** separately (replicate, split, local cache, bounded load).
10. Test: keys moved on add / remove ≈ 1/N, all moved keys go to / come from the
    changed node, per-node share within target, replicas distinct, placement
    identical across two processes and two client languages.
11. Observe: per-node key count and request rate (max/avg), moved-key count per
    membership change, misroute or miss rate after changes, view version skew.

## Failure modes

- **hash mod N for a resizable pool** — ~90% miss storm when adding one node to
  ten (lab 1); thundering herd on the origin.
- **Ring with one point per node** — 5.6× hottest node; a failure doubles one
  neighbour's load and can cascade around the ring (lab 5–6).
- **Too many vnodes in replicated stores** — streaming / repair touches many
  peers, any two failures hit some range; tune (Cassandra 256 → 16 with
  allocation).
- **Jump hash for a cache cluster** — an arbitrary dead node forces
  renumbering and a 69% reshuffle (lab 14).
- **Replica walk without distinct-node check** — two replicas on one host
  (lab 18).
- **Clients with different member lists or different hashes** — split routing,
  duplicate entries, missed invalidations (lab 19–20).
- **Non-stable hash (`hash()` in Python, language-default hashCode)** — every
  restart reshuffles (lab 20).
- **Expecting vnodes to fix a hot key** (lab 17).
- **Bounded-load forwarding used for durable data** — placement depends on
  momentary load; lookups must probe forward and data drifts.
- **Maglev assumed minimally disruptive** — extra ~0.6 percentage points of
  remaps per removed backend; pair with connection tracking.
- **Weights by copy-pasting node ids** — uneven, hard to audit; use explicit
  weights.

## Application rules

- Prefer **design-consistent-hashing** when the bug is *which node owns a key*
  and *how many keys move or how uneven the load is* when nodes change.
- Prefer **design-cache-invalidation** when the bug is *stale cached values,
  TTLs, stampedes, delete-vs-update*.
- Prefer **design-distributed-locks** when the bug is *exclusive ownership with
  leases and fencing tokens*.
- Prefer **design-rate-limits** when the bug is *admitting or shedding traffic
  per client*.
- Prefer **design-bulkheads** when the bug is *isolating capacity per
  dependency*.
- English identifiers and docs in repo skills; keep cross-links to sibling
  skill ids exact.

## Aliases and tags

consistent hashing, hash ring, ring hashing, virtual nodes, vnodes, tokens,
rendezvous hashing, highest random weight, HRW, weighted rendezvous, jump
consistent hash, jump hash, Maglev hashing, consistent hashing with bounded
loads, hash-balance-factor, Ketama, shard placement, resharding, key remapping,
hash mod N, preference list, sticky routing, weighted nodes, hot key.

## References

Algorithm decision table, numbers, knobs, and counterexamples:
`references/consistent-hashing-tables.md`.
