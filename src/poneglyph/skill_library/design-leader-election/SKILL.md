---
name: design-leader-election
description: "Elect and run a single active instance (scheduler, controller, primary, relay, shard owner) safely: first try designs that need no leader (sharded ownership, idempotent work, conditional writes), then pick the election source (consensus store lease, Kubernetes Lease, ZooKeeper ephemeral-sequential, DynamoDB lease, embedded Raft), size LeaseDuration > RenewDeadline + RetryPeriod with a margin for clock-rate skew and cancellation latency, take over only after observing an unchanged record for a full lease on the local monotonic clock, couple renewal to the work instead of a background heartbeat, stop leader work before the lease can lapse, propagate the term/epoch to every resource, make work durable before announcing it, publish leader identity and transitions, and use majority quorums instead of two-node heartbeat failover. Fencing-token protocol details stay in design-distributed-locks. Python lab 29/29."
metadata:
  version: "1.0.0"
  tags: "leader-election, leader, primary-election, singleton-controller, active-passive, standby, failover, lease, leader-lease, lease-duration, renew-deadline, retry-period, heartbeat, step-down, kubernetes-lease, coordination.k8s.io, client-go-leaderelection, ReleaseOnCancel, OnStoppedLeading, etcd-election, campaign, proclaim, observe, zookeeper-election, ephemeral-sequential, herd-effect, curator-leaderlatch, dynamodb-lock-client, record-version-number, kinesis-kcl-lease, raft, raft-term, election-timeout, randomized-timeout, split-vote, pre-vote, check-quorum, lease-read, chubby, sequencer, epoch, term, fencing, split-brain, stonith, quorum, majority, witness, two-node-cluster, clock-skew, clock-rate, monotonic-clock, gc-pause, leader-transitions, zero-or-two-leaders, sharded-leadership, partition-ownership"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our three replicas of a billing scheduler use a Kubernetes Lease with leaseDuration 15s, renewDeadline 14s, a background heartbeat goroutine and ReleaseOnCancel=true; after a node hiccup two replicas both ran the nightly invoice job. Redesign the leader election so at most one replica acts, failover stays under a minute, and duplicate actions are rejected even if timing assumptions break."
  resources: "references/leader-election-tables.md"
---

# Design leader election

Use when exactly one instance of a component should actively do something
while others wait: a cron-style scheduler, a Kubernetes controller or
operator, a database primary, an outbox or CDC relay, a cache warmer, the
owner of a shard, partition or queue, or a coordinator that assigns work. Also
use when reviewing code built on the Kubernetes Lease API / client-go
`leaderelection`, etcd `concurrency.Election`, ZooKeeper or Curator recipes,
the DynamoDB lock client, a "leader" row in a SQL table, Redis keys, or an
embedded Raft library, and when diagnosing "two leaders", "no leader",
flapping leadership or slow failover. Inputs are what the leader does (and
which effects leave the process), what a second concurrent leader would cost,
the acceptable failover time, the coordination store and its consistency
model, the runtime's pause behaviour, the clock setup, and how many replicas
exist across which failure domains. Produce: a decision on whether a leader is
needed and at what scope, the election mechanism, the timing parameters with
their arithmetic, the step-down and hand-over protocol, how the epoch reaches
each protected resource, leader discovery and audit, and tests for the bad
schedules.

**Cross-skill ownership.** The fencing-token protocol itself (issuing,
carrying, installing and checking monotonic tokens, owner-checked release and
renewal, the Redlock debate, efficiency vs correctness classification of one
lock) belongs to `design-distributed-locks`; this skill decides when a
leader's epoch must be fenced and where, then defers to it. Mapping keys to
owners without an election (rings, rendezvous, jump hash) is
`design-consistent-hashing`. SIGTERM drain, readiness and probe design are
`design-graceful-shutdown-and-health-checks`; this skill only adds "resign
after the work is drained". Making redriven work safe to repeat is
`design-idempotency-keys`. Timeouts and retry
budgets on coordination calls are `design-backoff-and-timeouts`. In-process
thread races are `prevent-database-race-conditions`. Implementing a consensus
algorithm from scratch is out of scope; this skill covers choosing and
configuring one.

## Knowledge that changes decisions

- **Exactly one leader cannot be guaranteed; design for zero or two.** AWS
  Builders' Library: in a distributed system there can "mostly be one
  leader", with zero or two during failures. Google SRE (Managing Critical
  State) calls leader election a reformulation of asynchronous consensus that
  "cannot be solved correctly by using heartbeats". The useful question is
  what a second concurrent leader does to the system; if the work is
  idempotent, two leaders cost efficiency only, and a weaker election is
  acceptable. If two leaders corrupt data, the resource must reject the old
  one (epoch fencing) and the election must depose the old leader before
  admitting a new one.

- **Often the best leader election is none.** AWS prefers idempotent APIs,
  optimistic locking, and workflow engines before a leader, because a single
  leader is a single point of failure, scaling, and trust, and complicates
  partial deployments (one-box, blue/green). When a leader is needed, shrink
  its scope: many leaders each owning a shard (DynamoDB, EBS, Kinesis KCL
  per-shard leases) bound the blast radius and remove the scaling ceiling.

- **Leases are the common mechanism; they use durations, not shared time.**
  A lease stores the holder and a lease duration in a consistent store; the
  holder renews it, and others take over only after it stops being renewed.
  client-go's elector "only acts on timestamps captured locally": a candidate
  records when *it* observed the record change and waits a full
  `LeaseDuration` without seeing another change; it does not trust the
  `renewTime` written by another node. The DynamoDB lock client stores no
  absolute times, only a lease duration and a record version number (a GUID);
  a waiter expires the lock only if the same version is still there after a
  full lease. Comparing a remote wall-clock timestamp to the local clock
  turns any clock offset into stolen leases (lab: 60 s skew steals a lease
  renewed a moment ago). Measure on a monotonic clock; a clock that jumps
  backwards breaks the duration assumption itself (AWS).

- **The timing arithmetic is a race between two clocks.** client-go rejects
  configs unless `LeaseDuration > RenewDeadline > 1.2 x RetryPeriod`. After a
  successful renew the leader waits `RetryPeriod`, then retries for up to
  `RenewDeadline` before cancelling its leader context, so the old leader can
  act for about `RetryPeriod + RenewDeadline` of its own time; a candidate
  waits `LeaseDuration` of its own time. With the core defaults 15/10/2 s the
  margin at equal clock rates is about 3 s, and it shrinks when the
  candidate's clock runs fast, the leader's runs slow, or leader work takes
  time to notice cancellation (lab: candidate clock 1.3x fast gives about
  0.46 s of overlap; a 5 s cancellation tail gives 2 s). client-go documents
  the tolerated clock-rate ratio as roughly `LeaseDuration / RenewDeadline`
  (60/30 tolerates one node running twice as fast) and says tolerance to skew
  and API latency "varies inversely to master availability": longer leases
  mean slower failover. A config like 15/14/2 passes validation yet has a
  negative margin (lab: 1 s of overlap even with perfect clocks).

- **Timing gives liveness; correctness needs fencing.** client-go states
  plainly that it "does not guarantee that only one client is acting as a
  leader (a.k.a. fencing)". A GC pause, VM freeze, or blocked syscall longer
  than the margin lets the old leader keep acting after the new one starts.
  Chubby's answer is the sequencer: the primary passes it to every server it
  talks to, which check it is still current, with lock-delay as a weaker
  fallback for servers that cannot check. Use a monotonic epoch from the
  election source: Raft term, etcd leader key create revision
  (`Election.Rev()`), ZooKeeper zxid or sequence number, or a counter bumped
  with a conditional write on every leadership change. A Lease
  `leaderTransitions` count or DynamoDB record GUID is not sufficient by
  itself: the GUID is not ordered, and a count is only safe if the resource
  checks it atomically against the highest value it has seen. The protocol
  details live in `design-distributed-locks`.

- **Where the heartbeat runs decides which failure you get.** AWS advises
  against heartbeating leases from a background thread: if the thread cannot
  interrupt the work when the lease expires, you get a correctness bug; if
  the work thread dies or hangs while the heartbeat thread keeps renewing,
  the lease is held forever and nothing fails over (lab). Tie renewal to the
  work's progress or a health check of the work loop, check remaining lease
  time before each externally visible side effect, and make leader work
  cancellable from the elector's context (`OnStartedLeading(ctx)`).

- **Step down on any doubt, and release only after work stops.**
  `OnStoppedLeading` should stop all leader work; many controllers simply exit
  the process, which is the most reliable way to stop goroutines and timers.
  `ReleaseOnCancel` releases the lease on shutdown for faster failover, but
  client-go warns that you "must ensure all code guarded by this lease has
  successfully completed prior to cancelling the context", otherwise two
  processes act at once (lab). Kubernetes v1.36 adds an alpha gate for
  kube-controller-manager to release its lock on exit for the same reason.

- **Election recipes have scaling traps.** The ZooKeeper recipe uses
  EPHEMERAL|SEQUENTIAL znodes; the lowest sequence leads, and each candidate
  watches only its predecessor, so a leader exit wakes one process instead
  of all of them (the herd effect; lab: 49 notifications vs 1 with 50
  candidates). The znode with no predecessor does not mean the process knows
  it is leader; write an explicit acknowledgment when leader setup finishes.
  A create that succeeded on the server but whose reply was lost leaves an
  orphan node: embed a GUID in the name and look for it after a recoverable
  error. etcd's `Campaign` blocks until elected, `Proclaim` updates the
  leader's value without re-election, `Observe` streams ordered leader
  changes; an election is tied to a session lease, so a lost session means
  lost leadership.

- **Quorum, not heartbeats, prevents split brain.** SRE's two-node file server
  case: each side that loses heartbeats sends STONITH and takes over; on a
  lossy network the commands are lost (two leaders) or both delivered (no
  leader). Majority quorums need 2f+1 members to tolerate f failures; three is
  the minimum useful size, two tolerates no failure, and a fourth node adds
  no tolerance over three (lab). Two data nodes need a third voter or witness
  in another failure domain.

- **Embedded Raft has its own timing rules.** Raft guarantees at most one
  leader per term; split votes are avoided with randomized election
  timeouts (paper example 150-300 ms) and the requirement
  `broadcastTime << electionTimeout << MTBF` (lab: identical timeouts give
  split votes nearly every time, randomized ones about 16%, and a broadcast
  time close to the timeout brings them back). etcd raft's `PreVote` (thesis
  9.6) stops a rejoining partitioned node with an inflated term from deposing
  a healthy leader; `CheckQuorum` makes a leader step down when it has not
  heard from a majority for an election timeout. Lease-based reads
  (`ReadOnlyLeaseBased`) rely on bounded clock drift and require
  `CheckQuorum`; Chubby serves reads from the master only while its master
  lease, promised by a majority, is unexpired.

- **Hand-over decides whether failover loses work.** AWS: always make work
  durable before telling others it is complete, so a new leader can redrive
  anything not finished; idempotency lets it redo partially done work safely.
  Announcing before persisting loses the task on a crash (lab). Keep an audit
  trail of who led when, publish the current holder (Lease `holderIdentity`,
  etcd leader value, a ZooKeeper data node), and alert on the rate of leader
  transitions; client-go suggests raising `RetryPeriod` and `LeaseDuration`
  until that rate is stable and low.

Tables for mechanism choice, timing budgets, failure schedules, and sources
are in [leader election tables](references/leader-election-tables.md). Read
them when picking a backend, sizing timings, or writing the failure tests.

## Method

1. List every action the leader takes and every effect leaving the process.
   For each, write what a duplicate or concurrent execution costs. If every
   effect is idempotent or already conditional, a leader may only be an
   efficiency choice; say so.
2. Try to remove or shrink the leader: per-key or per-shard ownership with
   leases, a queue with one consumer per partition, conditional writes, or a
   workflow service. Keep one global leader only for work that cannot be
   partitioned, and record why.
3. Choose the election source by the store you already operate and its
   consistency: Kubernetes Lease for in-cluster controllers, etcd or ZooKeeper
   sessions for infrastructure, a strongly consistent database row with
   conditional updates (DynamoDB conditional writes, `UPDATE ... WHERE
   version = ?`) for application services, an embedded Raft library only when
   the component replicates its own state. Prefer a well-tested client over a
   home-made loop. Never elect from an eventually consistent or failover-prone
   store without an epoch check at the resources.
4. Size the timings: measure p99 coordination-call latency and observed
   pauses, then pick `RetryPeriod`, `RenewDeadline` and `LeaseDuration` so
   that `LeaseDuration - (RenewDeadline + RetryPeriod)` covers clock-rate skew
   and the time leader work needs to stop. Write the expected failover time
   (about `LeaseDuration` plus one retry) next to the config and check it
   against the availability target.
5. Make takeover use local observation: record when the lease record version
   last changed on a monotonic clock and wait a full lease; never subtract a
   remote timestamp from the local clock.
6. Couple liveness to the work: renew from (or gated by health of) the work
   loop, run all leader work under a context the elector cancels, check the
   remaining lease before each external side effect, and exit or hard-stop on
   `OnStoppedLeading`. Release the lease explicitly only after the work has
   stopped.
7. Carry the epoch: read the term or revision when leadership is gained,
   install it at each protected resource before the first effect, and send it
   with every write; follow `design-distributed-locks` for the checks. For
   effects that cannot be fenced, make them idempotent and redrivable.
8. Order hand-over: persist progress and intent before announcing completion,
   and let a new leader resume from durable state. Treat any uncertain step
   as not done and redrive it idempotently.
9. Size the quorum: at least three voters in distinct failure domains, an odd
   count, a witness for two-node data pairs; no heartbeat-plus-STONITH
   failover for correctness-critical state. For embedded Raft, randomize
   election timeouts, keep broadcast time well below the timeout, and enable
   `PreVote` and `CheckQuorum`; use lease reads only with bounded clock drift.
10. Make leadership visible: export holder identity, term, and acquisition
    time, log every transition with old and new holder, and alert on
    transition rate and on "no leader" duration.
11. Test the bad schedules in isolation: pause the leader (SIGSTOP, debugger,
    injected sleep) past the lease and assert its resumed write is rejected;
    partition the leader from the store and assert it stops before the
    candidate starts; kill the work thread while renewal runs and assert
    failover happens; skew one node's clock and assert no early takeover; crash
    between persist and announce and assert the new leader redrives.

## Boundaries and failure modes

Common failures: assuming the library guarantees one leader; electing a
global leader for work that could be sharded or made idempotent;
`RenewDeadline` almost equal to `LeaseDuration`; comparing the holder's
`renewTime` with the local wall clock; heartbeating from a background thread
that cannot stop hung work; leader work that ignores context cancellation;
`ReleaseOnCancel` with work still in flight; no epoch at resources, so a
paused leader writes after failover; using an unordered GUID or a lease
holder name as a fencing token; ZooKeeper candidates all watching the leader
node; ignoring lost create replies; two-node heartbeat failover with STONITH;
even-sized quorums placed in one failure domain; fixed Raft election timeouts;
lease reads without `CheckQuorum` or under unbounded clock drift; announcing
work as done before it is durable; and no metric or log for leadership
changes. Treat a leader design as unproven until the pause, partition,
hung-worker, clock-skew and crash-handover tests pass.

Completion means each leader effect has a recorded cost of duplication; the
leader's scope is justified; the election source and its consistency are
named; timing values come with the margin arithmetic and failover estimate;
takeover is local-observation based; renewal, cancellation and step-down are
tied to the work; the epoch reaches every protected resource or the effect is
idempotent; hand-over persists before announcing; the quorum layout is
written down; leadership is observable; and the bad-schedule tests pass.
