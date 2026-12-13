# Quorum replication tables

Supporting tables for `design-quorum-replication`. Core guidance is in
`SKILL.md`; open this file when choosing consistency levels, picking a
conflict strategy, sizing hint and repair windows, or writing replication
failure tests.

## Ownership vs sibling skills

| Concern | Owner |
|---|---|
| Leaderless N/R/W quorums, sloppy quorum, hints, read repair, anti-entropy, LWW vs version vectors/DVV/CRDT merges, tombstones and gc_grace | design-quorum-replication |
| Session guarantees over leader-follower async replicas (LSN/GTID tokens, sticky reads) | design-read-after-write-consistency |
| Majority quorums for leader election, terms, split brain | design-leader-election |
| Ring placement, vnodes, preference-list construction | design-consistent-hashing |
| Lost updates inside one SQL database | prevent-database-race-conditions |
| Mutual exclusion, fencing tokens | design-distributed-locks |
| Speculative/hedged replica reads | design-request-hedging |
| Per-replica fsync and crash safety | write-crash-safe-files |

## Quorum arithmetic (lab-verified)

| N | Majority q = floor(N/2)+1 | Failures tolerated at q | Note |
|---|---|---|---|
| 3 | 2 | 1 | Dynamo common (3,2,2) |
| 4 | 3 | 1 | Even N: more cost, same tolerance |
| 5 | 3 | 2 | |
| 6 | 4 | 2 | Cassandra QUORUM over RF 3+3 crosses DCs |
| 7 | 4 | 3 | |

Overlap rule: every R-set meets every W-set iff R + W > N (exhaustive for
N <= 7).

Availability with independent replica uptime p = 0.99:

| N | Required acks | P(success) |
|---|---|---|
| 3 | 1 (ONE) | 0.999999 |
| 3 | 2 (QUORUM) | 0.999702 |
| 3 | 3 (ALL) | 0.970299 |
| 5 | 3 (QUORUM) | 0.99999015 |

## Cassandra consistency levels and overlap

| Write CL | Read CL | Overlap guaranteed? | Comment |
|---|---|---|---|
| QUORUM | QUORUM | Yes (cluster-wide) | WAN latency on every op in multi-DC |
| LOCAL_QUORUM | LOCAL_QUORUM | Only for readers in the same DC | Cross-DC failover can miss own writes |
| EACH_QUORUM | LOCAL_QUORUM | Yes in every DC | Writes wait for every DC |
| ONE / LOCAL_ONE | ALL | Yes | Read availability = all replicas up |
| ALL | ONE | Yes | Write availability = all replicas up |
| ONE | ONE | No | PBS: p_stale = 2/3 for RF=3 per random pair |
| ANY | anything | No | Ack may exist only as a coordinator hint |

Writes go to all replicas regardless of CL; the CL is how many acks the
coordinator waits for. Read repair: `BLOCKING` (default) gives monotonic
quorum reads; `NONE` gives partition-level write atomicity.

## PBS staleness (Bailis et al. 2012)

p_stale = C(N−W, R) / C(N, R); k-staleness = p_stale^k.

| N | R | W | p_stale | k=3 | k=10 |
|---|---|---|---|---|---|
| 3 | 1 | 1 | 0.667 (paper prints 0.6) | 0.296 | 0.0173 |
| 3 | 1 | 2 | 0.333 | 0.037 | 1.7e-5 |
| 3 | 2 | 2 | 0 | 0 | 0 |
| 100 | 30 | 30 | 1.88e-6 | — | — |

t-visibility (time after commit for 99.9% consistent reads), production
fits from the paper:

| Environment | Config | 99.9% consistent after |
|---|---|---|
| LinkedIn Voldemort, SSD | N=3 R=W=1 | 1.85 ms |
| LinkedIn Voldemort, disk | N=3 R=W=1 | 45.5 ms |
| Yammer Riak | N=3 R=W=1 | 1364 ms |
| Yammer Riak | N=3 R=2 W=1 | 202 ms |

Lab WARS Monte Carlo (exponential delays, write mean 5 ms, others 1 ms),
N=3 R=W=1: P(consistent) 0.48 at t=0, 0.57 at 1 ms, 0.81 at 5 ms, 0.93 at
10 ms, 0.99 at 20 ms, 1.00 at 50 ms; R=W=2 and R=1/W=3 are 1.0 at t=0.

## Conflict-resolution strategies

| Strategy | Detects concurrency | Loses data when | Use for |
|---|---|---|---|
| LWW, server timestamps | No | Any concurrent RMW; lagging clock; ms ties; minority failed write with fast clock | Immutable / append-only cells only |
| LWW, client HLC or read-ts+1 | No | Truly concurrent writes | Single-writer-per-key mutable data |
| Version vectors, client IDs | Yes | Pruning creates false conflicts; growth with clients | Small, known writer sets |
| Version vectors, server IDs merged | Partly | False siblings, sibling explosion | Avoid |
| Dotted version vectors (DVVSet) | Yes, exact | Only by the app's merge | Riak 2.0+ siblings (`dvv_enabled`) |
| CRDT (G-set, OR-set, PN-counter, maps) | Built in | Never for the modelled ops | Sets, carts, counters, flags |
| Consensus (Cassandra LWT, Riak strong) | Serializes | — (unavailable without majority) | Uniqueness, balances, CAS |

Jepsen numbers (2013): Riak LWW, healthy cluster, 71% of acknowledged writes
lost; with partition 91%; PR=PW=R=W=quorum 92%; allow_mult + set-union CRDT 0%.
Cassandra quorum + lock service 28% lost; ms server timestamps ~1 in 200 rows
mixed; CQL set adds 0% lost.

## Convergence mechanisms

| Mechanism | Scope | Guarantee | Key limits (Cassandra defaults) |
|---|---|---|---|
| Hinted handoff | Writes missed by a down replica | Best effort | `max_hint_window` 3 h; `write_request_timeout` 2 s; throttle 1024 KiB/s per thread; 2 delivery threads |
| Read repair | Keys read, replicas contacted | Monotonic quorum reads when blocking | Background chance removed in 4.0 |
| Anti-entropy repair (Merkle) | Whole ranges | Complete | Must finish within `gc_grace_seconds` |
| Tombstone grace | Deletes | Prevents zombies if repair runs in time | `gc_grace_seconds` 864000 (10 days) |

Hint replay example (Cassandra docs, lab-checked): 100 Mbit/s ingest for a
10-minute restart ≈ 6.98 GiB of hints ≈ 1.99 h at 1024 KiB/s.

Merkle diff (lab): 1024 leaves, 3 differing keys → 55 hash comparisons; equal
trees → 1 comparison.

## Failure-injection test checklist

| Test | Expected with a correct design |
|---|---|
| Two clients read-modify-write the same key concurrently | Both updates survive (siblings/CRDT) or one is rejected (CAS) |
| Writer clock 50 ms behind, causally later write | Later write wins (HLC / read-ts+1) |
| Write reaches 1 of 3 replicas, client sees failure | App treats outcome as unknown; retry is idempotent |
| Successive quorum reads around an in-flight write | Never older than a previous read (blocking read repair) |
| Primaries down, sloppy quorum write, then primaries back | Read sees the write after handoff, or strict quorum rejected it |
| Replica down longer than hint window | Repair scheduled; stale reads bounded |
| Delete while replica down, purge after gc_grace | Repair ran first; no zombie |
| Many concurrent writers on one key | Sibling count bounded by concurrent writes (DVV) |

## Sources

- DeCandia et al., "Dynamo: Amazon's Highly Available Key-value Store", SOSP 2007 — https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf
- Bailis et al., "Probabilistically Bounded Staleness for Practical Partial Quorums", VLDB 2012 — https://arxiv.org/abs/1204.6082
- Apache Cassandra docs: Dynamo architecture — https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html
- Apache Cassandra docs: Read repair — https://cassandra.apache.org/doc/latest/cassandra/managing/operating/read_repair.html
- Apache Cassandra docs: Hints — https://cassandra.apache.org/doc/latest/cassandra/managing/operating/hints.html
- Apache Cassandra docs: Tombstones — https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html
- Apache Cassandra source, `ConsistencyLevel.quorumFor` — https://github.com/apache/cassandra/blob/trunk/src/java/org/apache/cassandra/db/ConsistencyLevel.java
- Riak KV docs: Replication properties (N/R/W/PR/PW/DW, sloppy quorum) — https://docs.riak.com/riak/kv/latest/developing/app-guide/replication-properties/index.html
- Riak KV docs: Causal context (vector clocks, DVV, siblings) — https://docs.riak.com/riak/kv/latest/learn/concepts/causal-context/index.html
- Preguiça et al., "Dotted Version Vectors: Logical Clocks for Optimistic Replication" — https://arxiv.org/abs/1011.5808
- Dotted Version Vector Sets reference implementation and README — https://github.com/ricardobcl/Dotted-Version-Vectors
- Kingsbury, "Jepsen: Riak" (2013) — https://aphyr.com/posts/285-call-me-maybe-riak
- Kingsbury, "Jepsen: Cassandra" (2013) — https://aphyr.com/posts/294-call-me-maybe-cassandra
- Kulkarni et al., "Logical Physical Clocks and Consistent Snapshots in Globally Distributed Databases" (HLC), 2014 — https://cse.buffalo.edu/tech-reports/2014-04.pdf
- Lamport, "Time, Clocks, and the Ordering of Events in a Distributed System", 1978 — https://lamport.azurewebsites.net/pubs/time-clocks.pdf
- Attiya, Bar-Noy, Dolev, "Sharing Memory Robustly in Message-Passing Systems", JACM 1995 (ABD read write-back), DOI 10.1145/200836.200869

## Lab

Python stdlib package under `labs/qr-lab` (`quorum.py`,
`test_quorum.py`): 28 tests; run `python3 -m unittest -v test_quorum`.
