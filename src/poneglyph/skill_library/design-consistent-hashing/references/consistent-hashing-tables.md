# Consistent-hashing decision tables and counterexamples

Companion to `design-consistent-hashing`. Numbers follow Karger et al. (STOC
1997), Thaler & Ravishankar (HRW), Lamping & Veach (jump consistent hash,
2014), Mirrokni / Thorup / Zadimoghaddam (bounded loads, 2016), Eisenbud et al.
(Maglev, NSDI 2016) and DeCandia et al. (Dynamo, SOSP 2007). "Lab n" refers to
the author's Python lab (21/21 checks, files not included).

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Which node owns a key; keys moved on resize; per-node balance; replica choice | **this skill** |
| Stale entries, TTLs, stampedes, invalidation fan-out | `design-cache-invalidation` |
| Exclusive ownership with leases and fencing tokens | `design-distributed-locks` |
| Per-client admission, priority shedding | `design-rate-limits` |
| Capacity isolation per dependency | `design-bulkheads` |
| Copying data during a reshard (dual-write, backfill, cut-over) | `migrate-live-schemas` |

## Algorithm decision table

| Algorithm | Lookup | Memory | Balance | Arbitrary removal | Moves on change | Best fit |
| --- | --- | --- | --- | --- | --- | --- |
| hash mod N | O(1) | none | random | yes, but reshuffles | ~N/(N+1) (lab 1) | Fixed N only |
| Ring, 1 point/node | O(log N) | N | std/mean ≈ 1.0, max 5.6× (lab 4–5) | yes | ~1/N, one successor absorbs it (lab 6) | Never alone |
| Ring + k vnodes | O(log kN) | kN | std/mean ≈ 1/sqrt(k) (lab 4) | yes | ~1/N spread over many nodes | Large caches, Dynamo-style stores |
| Rendezvous / HRW | O(N) | N | random, no vnodes (lab 9) | yes | ~1/N, spread over all (lab 7–8) | Small N, top-r replicas, weights |
| Weighted HRW (-w/ln u) | O(N) | N | share ∝ w (lab 10) | yes | only to/from changed node (lab 11) | Heterogeneous capacity |
| Jump consistent hash | O(ln n) | none | ~perfect (std err 7.6e-9) | **only last bucket** | exactly 1/(n+1) on grow (lab 12) | Numbered, replicated shards |
| Bounded loads on ring | O(log N) + probes | N | max ≤ ceil(c·m/n) (lab 15) | yes | O(1/ε²) × optimum | Request routing with load caps |
| Maglev table | O(1) | M (prime ≫ N) | floor/ceil(M/N) entries (lab 16) | yes | slightly above minimal (lab 16) | L4 load balancers |

## Vnode count vs balance (share std/mean, 100 nodes)

| Points per node | Lab std/mean | Lamping-Veach std error | Lab max/avg | Paper 99% bucket-size interval |
| --- | --- | --- | --- | --- |
| 1 | 1.01 | 0.998 | 5.61 | 0.005–5.25 |
| 10 | 0.31 | 0.315 | 1.83 | 0.37–1.98 |
| 100 | 0.10 | 0.0997 | 1.27 | 0.76–1.28 |
| 1000 | 0.030 | 0.0316 | 1.09 | 0.92–1.09 |

Rule of thumb: target deviation d needs k ≈ 1/d² points per node. Cost: k·N
ring entries, slower rebuilds, and in replicated stores more streaming peers
(Cassandra 4.0 default `num_tokens` 256 → 16 plus
`allocate_tokens_for_local_replication_factor: 3`, CASSANDRA-13701).

## Key movement on membership change (lab)

| Change | Scheme | Keys moved | Where they go |
| --- | --- | --- | --- |
| 10 → 11 nodes | mod N | 90.9% | everywhere |
| 10 → 11 nodes | ring, 200 vnodes | 9.5% | only new node |
| 10 → 11 nodes | HRW | 9.1% | only new node |
| 10 → 11 buckets | jump | 9.1% | only bucket 10 |
| remove n3 of 10 | ring / HRW | n3's share only (~10%) | spread over survivors |
| remove bucket 3 of 10 | jump, renumber survivors | 68.9% | everywhere |
| remove bucket 3 of 10 | jump, move last bucket into slot 3 | 19.0% (theory 0.1 + 0.1·8/9) | two buckets' worth |
| remove 1 of 100 | Maglev M=65537 | 1.6% of entries | vs 1.0% minimum |
| weight d 4 → 5 | weighted HRW | 5.4% (theory 5/11 − 4/10) | only to d |

## Bounded loads knobs

| Knob | Meaning | Values |
| --- | --- | --- |
| c = 1 + ε | max load ≤ ceil(c·m/n) | 1.25–2 (Vimeo 1.25) |
| HAProxy `hash-balance-factor` | percent of average concurrent load, with `hash-type consistent` | 0 = off; 125–200 typical |
| Search cost | expected bins probed | O(1/ε²) for c ≤ 2; 1 + O(log c / c) for c ≥ 2 |
| Moves per bin add/remove | expected | O(m / (n·ε²)) for c ≤ 2 |

Lab 15: m = 1000 keys, n = 100 single-point nodes — plain ring max 36 (avg 10),
bounded c = 1.25 max 13 = cap. Load-dependent placement: use for routing live
requests, not for where durable data lives.

## Maglev table construction

| Step | Rule |
| --- | --- |
| Table size M | prime (65537 default, 655373 "large"); M ≫ N |
| Permutation | offset = h1(name) mod M; skip = h2(name) mod (M − 1) + 1; perm[j] = (offset + j·skip) mod M |
| Fill | backends take turns claiming next unfilled slot in their permutation |
| Result | each backend gets floor or ceil(M/N) entries (lab 16: 655–656) |
| Build time (paper) | 1.8 ms at 65537, 22.9 ms at 655373 |
| Overprovisioning needed at M = 65537, 1000 backends (paper) | Karger 29.7%, Rendezvous 49.5%, Maglev ~0 |

## Replica selection

| Approach | Distinct physical nodes? | Notes |
| --- | --- | --- |
| Next r ring points | No — 30.9% of keys had a duplicate with 100 vnodes, 10 nodes, r = 3 (lab 18) | Bug |
| Dynamo preference list | Yes | Skip points owned by already-chosen physical nodes |
| HRW top-r | Yes | Natural; also skip same rack / zone |
| Jump hash | n/a | Replicate each bucket separately |

## Counterexamples

| Anti-pattern | What goes wrong | Fix |
| --- | --- | --- |
| `hash(key) % len(nodes)` for caches | ~90% misses on +1 node (lab 1) | Ring + vnodes or HRW |
| One point per node | 5.6× hottest node; failure doubles one neighbour (lab 5–6) | ≥ 100 vnodes or HRW |
| Jump hash with arbitrary node death | 69% reshuffle on renumber (lab 14) | HRW / ring, or replicate buckets |
| Python `hash()` / per-process seeds | Placement changes per restart (lab 20) | Specified hash (xxHash, Murmur3, fixed-key SipHash) |
| Clients with different member lists | ~1/N misroutes (ring), ~(N−1)/N (mod N) (lab 19) | One versioned membership view |
| More vnodes for a hot key | Node still ~11× average (lab 17) | Replicate / split key, local L1, bounded load |
| Naive replica walk | Two replicas on one host (lab 18) | Distinct-node preference list |
| Weights by duplicating node ids | Hard to audit, uneven | vnode count ∝ weight (lab 21), weighted HRW |
| Bounded loads for durable data | Data drifts with load | Use only for request routing |

## Observability

| Metric | Use |
| --- | --- |
| Per-node key count and request rate (max/avg) | Balance target met? |
| Keys moved per membership change | Should be ≈ 1/N |
| Miss / misroute rate after a change | Detects mod-N or view skew |
| Membership view version per client | Detects disagreement |
| Top-k key request share | Hot-key detection |
| Bounded-load forward count | How often c is binding |

## Primary sources

| Source | URL |
| --- | --- |
| Karger et al., Consistent Hashing and Random Trees (STOC 1997) | https://dl.acm.org/doi/10.1145/258533.258660 |
| Thaler & Ravishankar, Using Name-Based Mappings to Increase Hit Rates (IEEE/ACM ToN 1998) | https://ieeexplore.ieee.org/document/663936 |
| Lamping & Veach, A Fast, Minimal Memory, Consistent Hash Algorithm (2014) | https://arxiv.org/abs/1406.2294 |
| Mirrokni, Thorup, Zadimoghaddam, Consistent Hashing with Bounded Loads (SODA 2018) | https://arxiv.org/abs/1608.01350 |
| Google Research blog, Consistent Hashing with Bounded Loads | https://research.google/blog/consistent-hashing-with-bounded-loads/ |
| Rodland (Vimeo), Improving load balancing with a new consistent-hashing algorithm | https://medium.com/vimeo-engineering-blog/improving-load-balancing-with-a-new-consistent-hashing-algorithm-9f1bd75709ed |
| HAProxy commit: bounded-load hash algorithm | https://github.com/haproxy/haproxy/commit/4f88c636097bf5f7651c790700a8bf3fb82e5f67 |
| Eisenbud et al., Maglev: A Fast and Reliable Software Network Load Balancer (NSDI 2016) | https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud |
| DeCandia et al., Dynamo: Amazon's Highly Available Key-value Store (SOSP 2007) | https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf |
| Cassandra CASSANDRA-13701 (num_tokens 256 → 16) | https://github.com/apache/cassandra/commit/3cfc8502b82ba88da6ffc69fdad476f7fa0819ca |
