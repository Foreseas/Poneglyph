# Design saga compensation: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when one business operation must change state in two or more services,
databases or external providers that share no transaction, and the result
must end either fully done or semantically undone: order, payment, stock and
shipping; trip booking across hotel, flight and car; account provisioning
across several systems; or any workflow where a later step can fail after
earlier steps committed. Also use when reviewing an existing orchestrator,
event-driven choreography, workflow-engine code (Temporal, Step Functions,
durable functions) or a hand-written "rollback" chain that leaves partial
state, double-refunds, compensates things that never happened, or gets stuck.
Inputs are the steps and the service that owns each, which steps can be
undone and how, which effects are visible or irreversible to the outside
world (money moved, email sent, goods shipped), the timeouts and failure
signals each participant returns, and which concurrent requests read or
write the same data. Produce the classified step list with its order, the
compensation for every compensable step, the coordinator and its durable
state, the isolation countermeasures, the client-facing outcome contract,
and a failure-injection test plan.

## Knowledge

A saga replaces one atomic transaction with a sequence of local transactions
T1..Tn, each committed in its own service, plus compensations C1..Cn that
semantically undo them. The guarantee is saga atomicity, not ACID: the run
ends as T1..Tn, or as T1..Tj followed by Cj..C1, and never stays halfway.
Compensation is a new business action, not a database rollback: a refund is
not an erased charge (both show on the statement), a cancellation email
follows a confirmation email, and some effects have no undo at all.

Steps fall into three kinds. Compensable steps can be undone by a later
action (place a hold, reserve stock, create a pending record). The pivot is
the point of no return (capture the payment, ship the goods, call a provider
that cannot reverse); after it succeeds, the saga only moves forward. Retryable
steps follow the pivot, must be idempotent, and are retried until they
succeed, because there is nothing left to roll back to. Ordering follows from
this: put every check, hold and reservation first, a single pivot next, and
only steps that are guaranteed to eventually succeed after it. A step that can
fail on business rules after the pivot is a design error, because it can
neither be compensated nor retried into success. Prefer reservations with an
expiry (authorize then capture, hold then confirm) over doing the real thing
early and undoing it later.

Uncertain outcomes are the normal case. A timeout, lost response or crash
means the step may or may not have happened. Treat "unknown" as "possibly
happened": register the compensation before invoking the step, pass the step a
stable operation id created by the coordinator, and make the compensation
look that id up and do nothing if the forward effect is absent. Registering
the compensation only after the call returns success is the classic bug that
leaves a customer charged when the charge call timed out.

Messages in both directions can be duplicated and reordered. Forward requests
must be idempotent so a retry after a timeout does not book twice. Compensations
must be idempotent (they are delivered at least once and retried until done),
must not abort (a compensation that answers "cannot cancel" leaves the saga
with no consistent end, so business refusals belong in the forward step), and
must commute with their forward request: if Cancel arrives before or without
Book, the participant records a tombstone for that operation id so that a late
Book is rejected and the final state stays cancelled. In Caitie McCaffrey's
terms, forward requests can abort and are at most once in effect; compensating
requests cannot abort and are at least once.

The coordinator must survive crashes. Whether orchestrated (one coordinator
issues commands and tracks replies) or choreographed (each service reacts to
the previous service's event), the progress of each saga must be durable:
a saga log or state machine row recording, per step, started, completed,
failed, compensating and compensated, written before and after each request.
On restart, a step logged as started but not completed is in an unsafe state
and is resolved by retrying it idempotently or by aborting and compensating;
never by assuming it did not happen. State transitions and the commands they
emit must be published atomically, which is the transactional outbox's job.
Orchestration keeps the order, timeouts and compensation logic in one place
and suits sagas with more than a few steps or branching; choreography avoids a
central component but spreads the flow across handlers, makes cyclic event
dependencies and missing compensations easy, and needs a correlation id and a
reconstructable timeline to debug.

Sagas give up isolation. Other requests see committed intermediate states, so
anomalies appear: a dirty read of stock reserved by a saga that later
compensates, a lost update when a compensation writes an absolute value over a
concurrent change, a fuzzy read when two steps of one saga read different
values. Countermeasures (from the transaction model of Frank and Zahle, 1998,
made widely known by Chris Richardson): a semantic lock,
an explicit pending state that other operations must respect or refuse;
commutative updates, increments and decrements instead of read-then-write so
compensations cannot clobber others; a pessimistic view, reordering so risky
updates happen in retryable steps after the pivot; reread value, an optimistic
version check before updating; a version file that records operations so
out-of-order ones can be reordered; and by value, choosing stronger
coordination for high-risk requests. Pick per piece of shared data, and
accept a documented anomaly only when the business agrees.

## Method

1. Write the saga as a table: step, owning service, forward action, what is
   visible outside after it, compensation, and kind (compensable, pivot,
   retryable). Mark irreversible effects such as sent emails, captured money
   and shipped goods. See [the compensation matrix](compensation-matrix.md)
   for the classification and the failure cases per step.
2. Reorder. Move validations, holds and reservations before the pivot; keep a
   single pivot; ensure every step after it can only fail transiently. Split
   steps that mix a reversible and an irreversible effect, and turn early real
   actions into reservations with expiry where the participant allows it.
3. Choose orchestration or choreography and make the saga state durable: a
   saga id, the current state, per-step status and the operation id per step,
   updated in the same local transaction that emits the next command or event
   through an outbox. With a workflow engine, use its durable state instead of
   a hand-written table, and avoid workflow-level timeouts, terminate or reset
   that stop compensations from running.
4. For each step define the contract: a coordinator-generated operation id,
   idempotent handling on the participant, a per-step deadline, and an explicit
   distinction between business rejection (abort the saga), transient failure
   (retry with backoff) and unknown outcome (retry idempotently or compensate
   as if it happened).
5. Write each compensation so that it is registered before the forward call,
   is a no-op when the forward effect is absent, records a tombstone so a late
   forward request is rejected, never refuses for business reasons, and is
   retried with backoff until it succeeds, escalating to an alert and manual
   queue after a bounded time instead of silently stopping.
6. Add isolation countermeasures for each piece of data other requests touch:
   pending states with rules for readers and writers, commutative deltas,
   version checks, or reordering. Decide what the UI and APIs show for pending
   records.
7. Define the client contract: return a saga or order id at once and expose a
   pending, completed or compensated status with polling, webhook or push, or
   block until completion only when the expected latency allows. Never report
   failure while compensation is still running and money may move.
8. Instrument: saga id on every log line and message, state-transition
   metrics, age of the oldest non-terminal saga, compensation failures and
   manual-queue size, with alerts on stuck sagas.
9. Test by failure injection at every boundary: fail each step with a business
   error, a transient error and a timeout after the effect happened; crash the
   coordinator after each log write; deliver every command and compensation
   twice and out of order, including a compensation before its forward
   request; run two sagas on the same record concurrently. Assert the end state
   is either complete or fully compensated, with no double effect.

## Boundaries and failure modes

Common failures are registering a compensation only after a successful
response, so timed-out steps that did happen are never undone; compensations
that assume the forward step happened and refund or release twice or
something that was never taken; compensations that abort on business rules;
a cancel that arrives before the booking and is then overwritten by it;
steps after the pivot that can still fail permanently; treating a timeout as
"did not happen"; in-memory orchestration that forgets running sagas on
deploy or crash; state changes and outgoing commands written separately,
recreating the dual write; compensations that write absolute values and erase
concurrent changes; readers acting on pending reservations as if final;
workflow timeouts or forced termination that skip compensation; retries
without a bound or an escalation path, so failing compensations loop or stop
silently; choreographies with no correlation id and no owner for the whole
flow; and calling the saga done when the happy path passes without failure
injection.

Making one request safe to repeat belongs to the idempotency keys skill,
which every step and compensation here relies on. Publishing each state change
reliably belongs to the transactional-outbox skill. Retry schedules and
deadlines belong to the backoff and timeout skill. Mutual exclusion on a
single resource with fencing belongs to the distributed-locks skill, and
diagnosing a concrete race inside one service belongs to the race-condition
skill. Choosing a workflow engine or broker and modelling event-sourced
aggregates are out of scope.

Completion means every step is classified with a single pivot and nothing
permanently failable after it; each compensable step has an idempotent,
non-aborting, commutative compensation registered before its call; saga state
is durable and resumable with transitions published through an outbox;
isolation countermeasures and the client status contract are defined;
stuck-saga and compensation-failure alerts exist; and the failure-injection
tests end every run either complete or fully compensated without duplicate
effects.
