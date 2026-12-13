# Design distributed locks: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when more than one process, node or job instance may touch the same
resource and only one should: a scheduled job that must run once across a
cluster, a worker pool claiming the same item, a read-modify-write on shared
storage, a singleton that calls an external API, or a review of code built on
`SET key value NX PX`, Redlock, etcd or ZooKeeper locks, database advisory
locks or a home-made "locks" table. Inputs are the invariant the lock is meant
to protect, every effect performed while holding it (database writes, file or
object writes, messages, payments, emails, third-party calls), the lock store
and its replication and failover model, how long the critical section takes
and how its duration is distributed, and the runtime's pause behaviour (GC,
VM migration, CPU throttling, slow disks). Produce a decision on whether a
lock is needed at all, its classification as efficiency or correctness, the
fencing or conditional-write scheme at each protected resource, the acquire,
renew and release protocol, the lease length with its reasoning, the
behaviour when the lock store is unreachable, and a test that pauses a holder
past expiry and shows the stale write is rejected.

## Knowledge

A distributed lock is not a mutex. Nodes, clocks and the network fail
independently, so every practical lock has a timeout and is really a lease
(Gray and Cheriton, 1989): the holder may use the resource until the lease
expires, and a crashed holder cannot block everyone forever. The price is the
expiry gap. A holder can stop for longer than its lease, through a
stop-the-world GC pause, a page fault on network-backed disk, CPU starvation,
a VM migration or a SIGSTOP, or its request can sit in the network; GitHub
once saw packets delayed for about 90 seconds. Meanwhile the lease expires, a
second client acquires it legitimately, and the first resumes still inside its
critical section, convinced it holds the lock. Checking expiry just before the
write does not help, because the pause can fall between the check and the
write. Every log line stays green and two writers commit.

Ask first what happens if the lock fails. If the result is duplicated work or
a second harmless notification, the lock is an efficiency optimisation and a
single-node lease (set-if-absent with a TTL and an owner token, released by
atomic compare-and-delete) is enough, documented as approximate. If the result
is corruption, lost updates, a double charge or an irreversible action, the
lock is for correctness, and no lease alone can provide it: correctness has
to be enforced by the protected resource.

The fencing token is that enforcement. The lock service issues a number that
strictly increases with every grant; the holder sends it with every request;
the resource remembers the highest token it has accepted and rejects any lower
one. Client 1 gets 33, stalls, its lease expires; client 2 gets 34 and writes;
client 1 wakes and its write with 33 is refused. Tokens may skip values but
must never repeat or go backwards, which needs a linearizable source: a
consensus store revision (etcd `mod_revision` or the lock key's create
revision, ZooKeeper `zxid` or znode version), a database sequence, or a
leader epoch or term. A random owner value, a timestamp or a counter on one
replica that can fail over is not a fencing token. Redlock generates no
monotonic token, so it cannot fence; Kleppmann's further objection is that its
safety rests on bounded network delay, bounded pauses and bounded clock error.
Antirez's rebuttal argues it relies on elapsed time rather than synchronized
clocks; the practical test is not who wins the argument but what breaks if
the timing assumption fails.

Fencing has four steps, not two: issue the token, carry it, install it at the
resource before doing any work, and condition every effect on it still being
the newest. Junqueira's note on ZooKeeper fencing makes the install step
explicit: the new holder first marks the resource with its epoch so writes
from earlier holders fail, otherwise a stale holder's write can land before
the new holder's first write and still look current. A resource replicated
over several nodes needs the new epoch on every node it will touch, or a
reconfiguration ordered by the coordination service, which is how Kafka and
BookKeeper fence old leaders with epochs. If the lock store and the data are
the same system, the conditional write is the lock: etcd transactions that
compare revision and lease ID, an `UPDATE ... WHERE version = ?`, a
compare-and-swap, or an object store's conditional `If-Match` put. The etcd
documentation says this plainly: its lock API by itself cannot provide mutual
exclusion for resources outside etcd, and the lease mainly reduces aborted
requests.

Many effects cannot be fenced: a payment provider, an email gateway, a
webhook or a legacy service has no field for a token. For those the lock only
lowers the probability of a duplicate. Make the effect idempotent with an
operation key the downstream deduplicates on, route the work so one owner per
key exists without a lock, record intent in a fenced table and let a single
fenced sender act on it, or accept and document the duplicate risk.

Time handling decides liveness, never safety. A holder must count its lease
from the moment it sent the acquire or renew request, using a monotonic
clock, and treat it as expired early by a margin for drift; a successful reply
that arrives late does not restart the full TTL. A renewal watchdog helps the
common case and changes nothing in the bad one, because the pause that delays
the work also stops the watchdog, and a partition that blocks renewal is
exactly when another holder is admitted. Chubby adds a lock-delay: when a
holder vanishes without releasing, the server refuses the lock to others for a
bounded delay (at most a minute), which narrows the gap for unfenced clients
but does not close it.

Release and renewal must check ownership atomically. A bare `DEL key` after
the lease expired deletes the successor's lock and admits a third holder; a
blind `EXPIRE` extends someone else's lease. Store a unique owner value and
release or extend only if it matches, in one atomic operation. Database
locks behave differently: a row lock or transaction-scoped advisory lock ends
with its transaction, which the server enforces, but a session-scoped
advisory lock leaks when a pooled connection is returned without unlocking,
and any database lock holds a connection and its transaction open for the
whole critical section.

Schedules for each failure, the token sources per store, conditional-write
shapes, the lease-budget arithmetic and a stalled-holder test recipe are in
[fencing protocols](fencing-protocols.md). Read it when choosing a
token source, writing the resource-side check, sizing a lease or building the
test.

## Method

1. Write down the invariant and every effect inside the critical section.
   Check whether something already enforces the invariant without a lock: a
   unique constraint, a single-row conditional update, an idempotency key, a
   queue with one consumer per partition. Prefer those; they need no TTL.
2. Classify the lock as efficiency or correctness by asking what one
   duplicate or concurrent execution would cost. Write the answer next to
   the lock in code and design notes.
3. For an efficiency lock, use a single-node lease with a unique owner value,
   a TTL several times the typical critical section, and compare-and-delete
   release. Do not add Redlock or a five-node cluster; it costs more and still
   is not safe for correctness.
4. For a correctness lock, take the grant from a linearizable store (etcd,
   ZooKeeper, or the primary database) and obtain a monotonic token from it.
   For each effect, decide how the resource rejects stale holders: fence
   column or epoch check, conditional write on version, transaction in the
   same database, or, for unfenceable targets, idempotent operation keys or a
   fenced outbox.
5. Install the new token at each resource before the first real effect, and
   make every later write conditional on that token still being current.
   Treat a rejection as loss of the lock: stop, do not retry with the same
   token, and re-acquire only if the work is still needed.
6. Implement acquire, renew and release with owner checks. Time the lease
   from request send on a monotonic clock, keep a safety margin, stop
   admitting new work before the lease ends, and treat an acquisition timeout
   as unknown rather than as granted or refused.
7. Size the lease from measured critical-section duration and observed
   pauses plus headroom, choosing how long a crashed holder may block
   progress. Checkpoint work that runs longer than a few lease periods so a
   successor resumes instead of restarting.
8. Decide fail-closed or fail-open for when the lock store is unreachable,
   explicitly; "log and continue" is fail-open by accident. Lock the
   narrowest key that expresses the invariant.
9. Test the bad schedule: in an isolated environment, pause the holder past
   its lease (a breakpoint, an injected sleep, SIGSTOP), let a second process
   acquire and write, resume the first, and assert the resource rejected its
   write and nothing was duplicated. Also test release after expiry and lock
   store failover.

## Boundaries and failure modes

Common failures are treating a lease as a mutex; writing after an expiry
check that a pause can split; locks without TTL that block forever after a
crash; Redlock or a single Redis lock used for correctness; random owner
values or timestamps used as fencing tokens; tokens checked but never
installed at the resource, so a stale write slips in before the new holder's
first one; fencing on one replica of a replicated resource; protecting an
external API with a lock as if that prevented duplicates; bare `DEL` or blind
`EXPIRE` that releases or extends a successor's lock; restarting the full TTL
on a late reply; relying on a watchdog to make renewal safe; session advisory
locks leaking through connection pools; retrying a fenced rejection; locking a
whole table or service when one key would do; and silent fail-open when the
lock store is down. Treat any lock-based design as unproven until the
stalled-holder test passes.

Diagnosing in-process races, thread interleavings and memory-model bugs
belongs to the database race conditions skill. Making a repeated operation safe with
idempotency keys belongs to the idempotency keys skill, which this skill
relies on for unfenceable effects. Retry and timeout budgets around lock
calls belong to the backoff and timeout skill. Bounding how many workers run
at once, rather than excluding them, belongs to the rate-limit skill.
Implementing consensus or leader election from scratch is out of scope.

Completion means the invariant and its effects are listed; the lock is
classified with the reason recorded; correctness locks take tokens from a
linearizable source and every protected resource installs and checks them,
or has a stated idempotent fallback; release and renewal are owner-checked
and atomic; the lease length and fail-open or fail-closed choice are written
down with their reasoning; and a stalled-holder test shows the stale write
rejected.
