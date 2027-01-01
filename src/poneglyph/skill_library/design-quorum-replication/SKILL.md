---
name: design-quorum-replication
description: "Configure and reason about leaderless (Dynamo-style) quorum replication in Cassandra, ScyllaDB, Riak, Voldemort or a custom store: choose N, R and W from the overlap rule R + W > N (exhaustively true for N <= 7 in the lab) and the availability it costs (p=0.99: W=1 0.999999, W=2 0.999702, W=3 0.970299), quantify partial-quorum staleness with PBS (p_stale = C(N-W,R)/C(N,R): N=3 R=W=1 gives 2/3, k-staleness p^k, t-visibility), know why strict quorums are still not linearizable (in-flight or failed writes are not rolled back; blocking read repair restores monotonic quorum reads), why sloppy quorums and hinted handoff break overlap, why last-write-wins silently drops concurrent and clock-skewed writes (Jepsen: 71% loss on a healthy Riak cluster, 28% in Cassandra) and when version vectors, dotted version vectors, siblings, CRDT merges or hybrid logical clocks fix it, and how read repair, hints, Merkle-tree anti-entropy and tombstone gc_grace keep replicas converged without resurrecting deletes. Python lab 28/28."
metadata:
  version: "1.0.3"
  tags: "quorum-replication, quorum, quorums, leaderless-replication, dynamo-style, dynamo, amazon-dynamo-paper, n-r-w, r-plus-w-greater-than-n, R+W>N, replication-factor, consistency-level, tunable-consistency, cassandra-consistency-level, QUORUM, LOCAL_QUORUM, EACH_QUORUM, LOCAL_ONE, ONE, ALL, ANY, scylladb, riak, riak-kv, voldemort, n_val, pr-pw, primary-read, primary-write, dw, notfound_ok, strict-quorum, partial-quorum, sloppy-quorum, hinted-handoff, hints, max_hint_window, fallback-vnode, preference-list, read-repair, blocking-read-repair, monotonic-quorum-reads, write-back, abd, anti-entropy, merkle-tree, nodetool-repair, incremental-repair, tombstone, gc_grace_seconds, zombie-data, resurrected-deletes, pbs, probabilistically-bounded-staleness, k-staleness, t-visibility, wars-model, stale-read, eventual-consistency, last-write-wins, lww, lww-register, timestamp-conflict, clock-skew, write-timestamp, lost-update, silent-data-loss, concurrent-writes, version-vector, vector-clock, vclock, dotted-version-vector, dvv, dvvset, causal-context, siblings, allow_mult, sibling-explosion, semantic-reconciliation, shopping-cart-merge, crdt, or-set, g-set, hybrid-logical-clock, hlc, lamport-clock, causality, happens-before, failed-write-partially-applied, write-timeout, jepsen"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Cassandra cluster (RF=3 in each of two DCs) stores user carts; services write at LOCAL_ONE with server-side timestamps, read at LOCAL_QUORUM, and users report items vanishing after adds from two devices, deleted items coming back after a node was down for two weeks, and stale carts right after a DC failover. Explain which quorum, conflict-resolution and repair mechanisms cause each symptom, choose consistency levels and a conflict strategy, and specify tests that would have caught the data loss."
  resources: "references/quorum-replication-tables.md"
---

# Design quorum replication

Use when data is replicated to N nodes without a single leader per key and
each request waits for a subset of replicas: Cassandra/ScyllaDB consistency
levels, Riak `n_val`/`r`/`w`/`pr`/`pw`, Voldemort, a home-grown Dynamo-style
store, or a client that fans out writes to several caches or regions and
reads "the newest" answer. Also use when diagnosing lost writes, values that
flip back and forth between reads, deleted data that reappears, sibling
explosion, slow node recovery after hints pile up, or a claim that "QUORUM
reads and writes make it strongly consistent". Inputs are the replication
factor per DC, consistency levels per operation, how timestamps or causal
context are produced, which operations are read-modify-write, delete
patterns, node outage durations, repair cadence, and what a lost or stale
update costs. Produce: N/R/W per operation with the overlap and availability
arithmetic, the conflict-resolution strategy per data type, the repair and
tombstone plan, and tests that inject concurrency, clock skew, partitions and
failed writes.

**Cross-skill ownership.** Session guarantees over *leader-follower*
asynchronous replicas (LSN/GTID tokens, sticky reads, replica lag) are
`design-read-after-write-consistency`; this skill covers leaderless quorums.
Majority quorums for *electing* a single leader, terms and split brain are
`design-leader-election`. Placing keys on the ring and choosing vnode counts
are `design-consistent-hashing`. Lost updates inside one SQL database
(isolation levels, `SELECT ... FOR UPDATE`, CAS columns) are
`prevent-database-race-conditions`. Mutual exclusion and fencing are
`design-distributed-locks`. Speculative or hedged reads are
`design-request-hedging`. Local fsync durability of each replica is
`write-crash-safe-files`. Wall-clock and timezone handling in application
data is `handle-time-and-timezones`. Implementing Paxos/Raft (Cassandra LWT,
Riak strong consistency) is out of scope; this skill says when to switch to
them.

## Knowledge that changes decisions

- **Overlap needs R + W > N, and that is all it guarantees.** Every read set
  of size R meets every write set of size W exactly when R + W > N (lab 1,
  exhaustive for N <= 7). Majority is floor(N/2)+1 in both Cassandra
  (`quorumFor` = RF/2 + 1) and Riak; N=3 and N=4 both tolerate one failed
  replica, N=5 tolerates two, so even N adds cost without tolerance (lab 2).
  Writes are always *sent* to all N replicas; W only sets how many acks the
  coordinator waits for (Cassandra docs). Overlap makes some replica in the
  read set hold the latest *acknowledged* write; it says nothing about
  writes still in flight, failed writes, or which of two concurrent values
  wins.

- **Every R or W step trades availability and latency.** With independent
  replicas up 99% of the time, N=3: W=1 succeeds with p=0.999999, W=2
  0.999702, W=3 (ALL) 0.970299; N=5 at quorum 0.99999 (lab 4). Dynamo's
  common setting was (N,R,W) = (3,2,2); Cassandra and Voldemort deployments
  often run R=W=1 for latency (PBS survey). Multi-DC: Cassandra `QUORUM`
  counts all replicas (RF 3+3 → 4 acks, crossing the WAN); `LOCAL_QUORUM`
  (2 of 3 locally) only overlaps reads in the *same* DC, so a client that
  fails over to the other DC can read state that misses its own
  acknowledged writes (lab 3). `EACH_QUORUM` writes plus `LOCAL_QUORUM`
  reads overlap in every DC at the price of WAN write latency.

- **Partial quorums are quantifiably stale, not "eventually fine".** PBS
  (Bailis et al., VLDB 2012): a random read quorum misses a random write
  quorum with probability C(N−W,R)/C(N,R); N=3, R=W=1 gives 2/3 (the paper
  prints 0.6), R=1/W=2 gives 1/3, N=100, R=W=30 gives 1.88e-6 (lab 5–6).
  Missing all of the last k writes decays as p^k: 0.30 for k=3, 0.017 for
  k=10 (lab 7). Because Dynamo-style stores send every write to all N, the
  real risk is a race in the first milliseconds (t-visibility, WARS model):
  in the lab with 5 ms mean write delay, R=W=1 is consistent 48% of the time
  at t=0, 93% at 10 ms, 99% at 20 ms, while R+W>N is 100% at t=0 (lab 8).
  Production fits: LinkedIn SSD reached 99.9% consistent reads 1.85 ms after
  commit vs 45.5 ms on spinning disks; Yammer's Riak at R=W=1 needed 1364 ms,
  R=2/W=1 202 ms. Write-latency tails, not N, dominate staleness, so measure
  them before choosing R=W=1.

- **Strict quorums are still not linearizable.** A write that has reached
  one of three replicas (in flight, or "failed" because W acks never came) is
  visible to a quorum read that happens to include that replica and
  invisible to the next quorum read that does not: values go back in time
  with R+W>N (lab 9). The ABD construction fixes this for single registers:
  the reader writes the newest value back to a quorum *before* returning.
  Cassandra's default `read_repair = BLOCKING` does exactly that and is what
  provides "monotonic quorum reads"; `NONE` gives partition-level write
  atomicity instead, and background `read_repair_chance` was removed in 4.0
  (lab 10–11). Even then, compare-and-set needs consensus (Cassandra LWT /
  Paxos, Riak strong consistency); quorum reads plus a lock service did not
  make Cassandra cells safe in Jepsen 2013 (28% of acknowledged writes lost
  under partitions).

- **A failed write is not a rolled-back write.** Coordinators do not undo
  replicas that applied a write when the consistency level is not met. Riak's
  docs: a PW failure "does not necessarily mean that the write has failed
  completely"; reachable primaries keep it and read repair or AAE spreads it
  (lab 12, 24). Treat timeouts and `UnavailableException`-style errors as
  "unknown outcome": retry only idempotent writes with the *same* timestamp
  or causal context, and never assume the old value is still in place.

- **Last-write-wins is a data-loss policy, not a merge.** Cassandra resolves
  every cell by timestamp (an LWW-element-set per row) and relies on NTP;
  Riak's `allow_mult=false` does the same. Two clients that read, modify and
  write the same cell lose one update (lab 13); a later write from a node
  whose clock lags is discarded (lab 14); a write that "failed" on a
  minority with a fast clock overwrites a successful majority write after
  repair (lab 15) — Jepsen measured 71% acknowledged-write loss on a healthy
  Riak cluster with LWW, 91–92% with partitions even at PR=PW=R=W=quorum.
  Equal timestamps are resolved per cell by the larger value, so two
  multi-column writes can mix ([1,−1] and [2,−2] become [2,−1]; lab 16), and
  millisecond server timestamps made 1 in 200 rows corrupt in Jepsen. LWW is
  safe only for immutable values (write each change to its own key, e.g. a
  UUID-keyed cell or a time-series row) or when one writer per key orders
  its own writes.

- **Causality metadata turns lost updates into visible siblings.** Version
  vectors (per-key `(actor, counter)` lists; Dynamo calls them vector clocks)
  tell "descends from" apart from "concurrent" (Dynamo's D3/D4/D5 example,
  lab 18). Concurrent versions are kept as siblings and reconciled by the
  application or a CRDT merge on the next write; the client must send back
  the causal context it read. Dynamo saw 99.94% of shopping-cart reads
  return one version, and divergence came from concurrent writers (busy
  robots), not failures. Truncating vectors (Dynamo drops the oldest entry
  above ~10) turns ancestors into false conflicts (lab 19). Server-id version
  vectors that merge on conflict produce false siblings; dotted version
  vectors tag each sibling with the dot of its own write and discard exactly
  what the client had seen (lab 20), which is why Riak 2.0+ recommends
  `dvv_enabled` against sibling explosion.

- **The merge function decides what survives.** Union merges keep every
  concurrent add (lab 21) but resurrect deletes — Dynamo: "an add to cart
  operation is never lost. However, deleted items can resurface"; an OR-set
  (unique add tags, removes record observed tags) keeps the delete and the
  concurrent add (lab 22). Merges must be associative, commutative and
  idempotent so replicas converge in any order. Business invariants such as
  "balance never negative" or "username unique" cannot be merged; route
  those keys through consensus (LWT/Paxos) or a single-leader store.

- **Hybrid logical clocks fix causal order, not concurrency.** If LWW stays,
  generate timestamps that respect happens-before: an HLC (Kulkarni et al.)
  or "max(now, read timestamp + 1)" makes a causally later overwrite win
  even when its node's wall clock lags, while staying within the observed
  skew of physical time (lab 17). Truly concurrent writes still lose one
  value under any total order.

- **Sloppy quorums keep writes available and void the overlap promise.**
  Dynamo and Riak write to "the first N healthy nodes" of the preference
  list; fallback nodes hold the value with a hint. W acks may then come from
  nodes outside the primary set, so a later read of R primaries can miss an
  acknowledged write although R+W>N (lab 23). Riak `pr`/`pw` (and Cassandra,
  which never counts hints toward CL except `ANY`) restore strict quorums at
  the cost of rejecting writes when primaries are down. Cassandra's `ANY`
  can acknowledge a write that exists only as a hint on the coordinator.

- **Hints, read repair and anti-entropy are layered, and only repair is
  complete.** Hints are best effort: Cassandra keeps them only for
  `max_hint_window` (default 3 h) of downtime, writes them after the 2 s
  write timeout, and replays at 1024 KiB/s per thread by default — a 10-min
  restart at 100 Mbit/s of ingest is ~7 GiB and ~2 h of replay (lab 26). A
  node down longer than the window stays stale until repair (lab 25). Read
  repair fixes only the keys read, at the replicas contacted. Anti-entropy
  compares Merkle trees per key range: equal roots mean no transfer, and the
  lab finds 3 differing keys among 1024 with 55 hash comparisons instead of
  1024 (lab 27).

- **Deletes are writes with an expiry, and repair must beat the expiry.** A
  tombstone shadows older values and is purged after `gc_grace_seconds`
  (default 864000 s = 10 days). If a replica missed the delete and the
  tombstone is purged before repair reaches it, its old value is treated as
  new data and repaired back everywhere — a zombie (lab 28). Complete a full
  or incremental repair on every range more often than `gc_grace_seconds`,
  never bring back a node that was down longer than that without wiping it,
  and use `only_purge_repaired_tombstones` where available.

- **Measured lab (Python stdlib, the author's own, files not included):
  28/28** — overlap exhaustive, majority/tolerance table, multi-DC
  LOCAL_QUORUM miss, availability by W, PBS closed form + Monte Carlo,
  k-staleness, WARS t-visibility, non-monotonic strict quorum, blocking read
  repair over all schedules, failed write not rolled back, LWW lost update /
  skew / minority overwrite / tie-break mix, HLC causal order, Dynamo
  vector-clock example, truncation false conflict, VV-merge vs DVV, sibling
  union, cart delete resurrection vs OR-set, sloppy quorum miss and handoff,
  strict quorum partial apply, expired hints, hint replay math, Merkle diff
  cost, tombstone zombie.

## Method

1. Inventory each table or bucket: replication factor per DC, read and
   write consistency levels per call site, timestamp source (client, server,
   HLC), whether causal context is round-tripped, read-modify-write paths,
   delete/TTL patterns, and the cost of a lost or stale update.
2. Classify data: immutable or append-only (LWW fine, write new keys);
   mergeable (sets, counters, carts → CRDT or sibling merge with DVVs);
   invariant-bearing (uniqueness, balances, sequences → consensus or a
   single-leader store, not quorum tuning).
3. Choose N/R/W per operation: R + W > N where readers must see acknowledged
   writes; same-DC quorums only if clients never read across DCs without a
   session token; record the availability arithmetic and the latency cost of
   each extra ack.
4. For partial quorums, fit write/ack/read latency distributions and compute
   PBS t-visibility and k-staleness; write the "99.9% consistent after X ms"
   number into the design instead of "eventually".
5. Decide read repair: blocking where monotonic quorum reads matter; `NONE`
   only where partition-level write atomicity matters more. Use consensus
   (LWT/strong consistency) for compare-and-set.
6. Make writes retry-safe: idempotent mutations, client-supplied stable
   timestamps or causal context, and "unknown outcome" handling on timeouts.
7. If LWW stays for mutable data, use HLC or read-timestamp+1 timestamps,
   alert on clock offset, avoid millisecond server timestamps, and never
   split one logical record across cells that can tie.
8. Plan convergence: strict (`pr`/`pw`) vs sloppy quorums; hint window vs
   expected outage length and replay throughput; scheduled repair interval
   below `gc_grace_seconds`; procedure for nodes down past either limit.
9. Prove with tests: concurrent read-modify-write from two clients, clock
   skew of tens of ms, writes that fail after reaching one replica,
   partitions with sloppy quorum, successive quorum reads around an in-flight
   write, node down past the hint window, delete while a replica is down then
   purge, and a sibling-count bound under concurrent writers.

Read [the tables](references/quorum-replication-tables.md) when you choose consistency
levels or a conflict strategy, size hint and repair windows, or write failure tests.

## Boundaries and failure modes

Common failures: assuming QUORUM/QUORUM is linearizable; disabling blocking
read repair and then seeing values flip; treating a write timeout as "not
written" and retrying with a new timestamp; LWW on mutable records with
server-side or millisecond timestamps; read-modify-write without causal
context; `allow_mult=false` "to avoid siblings"; vector clocks keyed by
client IDs without pruning, or truncated so ancestors look concurrent;
union-merging carts and resurrecting deletes; `LOCAL_QUORUM` everywhere with
cross-DC failover; `ANY` or sloppy quorums for data that must survive a
node loss; relying on hints for outages longer than `max_hint_window`;
repair intervals longer than `gc_grace_seconds`; and quorum-tuning a
uniqueness or balance invariant that needs consensus. Quorums bound which
replicas a request touches; they do not order concurrent writes, roll back
partial ones, or make invariants hold.

Completion means each data class has a stated conflict strategy; N/R/W per
operation come with overlap, availability and (for partial quorums) PBS
numbers; read repair, hint window and repair cadence are chosen against
outage and `gc_grace_seconds` arithmetic; timestamp or causal-context
generation is specified; and the lab-style concurrency, skew, failed-write,
partition and tombstone tests pass.
