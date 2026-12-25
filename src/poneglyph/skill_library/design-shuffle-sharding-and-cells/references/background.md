# Design shuffle sharding and cells: background

Longer explanation kept from the previous version of this skill (1.0.2). The SKILL.md rules take precedence where they differ.

Use when one tenant, request type, attack target or deploy can take down a
shared fleet — a poison request crashes workers as the balancer retries it
elsewhere, a DDoS on one customer saturates everyone, one tenant's OOM query
kills all queriers, or a bad binary reaches 100% of hosts at once — and the goal
is a *computable* scope of impact instead of "everyone". Also use when reviewing
tenant shard size settings (Grafana Mimir/Cortex/Loki), Kubernetes API Priority
and Fairness `handSize`/`queues`, Route 53 Infima, AZ siloing/drain designs, or a
plan to move a monolith to cells. Inputs are the isolation unit (tenant, account,
domain, API key), fleet size and zones, client retry behavior, state per tenant,
largest tenant size, and deploy pipeline. Produce: the shard or cell layout with
its impact math, routing state and where it lives, retry and fallback rules,
placement/migration procedure, deploy wave order, and failure-injection tests.

**Cross-skill ownership.** In-process compartments (semaphores, thread pools per
dependency) are `design-bulkheads`; this skill isolates *tenants across workers
and cells*. Key-to-node placement with minimal movement is
`design-consistent-hashing` (used here as a building block for stable shards and
cell maps). Per-client admission quotas are `design-rate-limits`; queue bounds are
`design-backpressure-and-bounded-queues`. Tenant *data* security boundaries
(RLS, silo/bridge/pool) are `isolate-multi-tenant-data`. Percentage rollouts and
bake times are `stage-progressive-rollouts`; this skill says which unit a wave
covers. Poison messages on queues are `design-dead-letter-and-poison-messages`.

## Knowledge that changes decisions

- **Plain sharding divides impact by the shard count; shuffle sharding by
  C(N,k).** With 8 workers in 4 fixed shards of 2, a poison tenant takes out its
  shard: 25% of customers. Giving every customer its own combination of 2 of the
  8 workers yields C(8,2)=28 virtual shards; a problem confined to one
  combination fully hits only customers with the *same* pair, ~1/28, 7× better
  at no extra hardware (AWS Builders' Library). Route 53 uses 2048 virtual name
  servers with 4 per domain: ~730 billion combinations, enough to give every
  domain a unique shard. Lab 1–2, 15, 18.

- **It only works if clients are fault-tolerant *inside* their shard.** A
  customer sharing one worker with the poison tenant survives only because it
  retries on, or races, its other members. A client or balancer that falls back
  to "any healthy worker" when its shard looks unhealthy carries the poison to
  the whole fleet and turns 1/28 back into 100% (lab 16–17). Keep retries and
  failover confined to shard members, and send the impaired tenant to dedicated
  quarantine capacity rather than spreading it.

- **Overlap is hypergeometric; compute it before choosing k.** Two random
  k-subsets of N share j members with probability
  C(k,j)·C(N−k,k−j)/C(N,k). Mimir's 4 of 50: 70.9% share nothing, 26.4% one,
  2.7% two, 0.08% three, 1/230,300 all four (lab 3; the docs round to 26%).
  Larger k improves single-attacker isolation but means each heavy tenant covers
  more of the fleet: Kubernetes APF's table (probability a low-intensity "mouse"
  flow is squished because all its queues are taken by "elephants") shows hand
  10 of 64 queues at 0.50 with 16 elephants vs 0.36 for hand 8, while for one
  elephant the larger hand wins (lab 4–6). The worst-case queued requests of one
  flow is `handSize × queueLengthLimit` (lab 7).

- **Cheap identities defeat shuffle sharding.** The isolation unit must be
  something an attacker cannot mint freely. Sixteen elephants with hand 12 of 32
  squish 99.4% of other flows (lab 19). Shard on paid account / verified tenant,
  not on per-request user agent, IP, or self-service sub-accounts; combine with
  per-account admission so many identities still share one budget.

- **The dealing function decides resize behavior.** Kubernetes' dealer turns a
  60-bit hash into k distinct cards (it rejects configs needing more than 60
  entropy bits, ⌈log2(deck)·hand⌉: 1024/6 allowed, 1024/7 rejected); it is
  deterministic and cheap but a deck change reshuffles >80% of hands (lab 8–10),
  fine for in-memory queues, harmful for stateful shards. Top-k rendezvous
  hashing (or Mimir's ring-based shuffle shard) changes at most one member per
  tenant when a node is added, and none when a non-member is removed (lab 11–12).
  Infima's StatefulSearchingShuffleSharder records assignments and searches for
  combinations that never overlap any existing shard by more than m members —
  Route 53 guarantees ≤2 of 4 shared; random dealing at the same density did
  exceed 2 (lab 13). Zone-aware dealing takes members from every AZ so one AZ
  loss never removes a whole shard (Infima Lattice, Mimir zone-awareness; lab 14).

- **Shuffle shards share workers; cells share nothing.** A bad deploy, config
  push or shared dependency outage hits *all* shuffle shards at once (lab 20).
  A cell is a complete, independent copy of the workload (compute plus state)
  serving a slice of partition keys; with 10 cells a cell failure touches 10%,
  with 100 cells 1% (AWS cell-based architecture whitepaper; lab 21, 30).
  Shuffle sharding can then be applied *inside* a cell or recursively for a
  customer's customers (lab 29).

- **The cell router must be the thinnest, statically stable layer.** It is the
  only component with global mapping state, so it holds no business logic,
  keeps routing from a locally cached mapping when the control plane or mapping
  store is down (data plane prefers availability, control plane prefers
  correctness), and keeps serving other cells when one is unreachable. A router
  that fetches the mapping per request makes the control plane a fleet-wide
  dependency (lab 24). Cross-cell calls go back through the router instead of
  cell-to-cell links.

- **Partition key, max cell size and an override table come first.** Pick a key
  present in nearly every call and aligned with the grain of the service
  (customer, account, resource). Cap cell size so a cell can be load-tested at
  full scale and stays under account quotas; a customer larger than one cell
  needs a composite key (customer plus a second dimension) to span cells
  (lab 26). Hash-modulo mapping is even but moves ~N/(N+1) of keys when adding a
  cell; consistent/rendezvous mapping moves ~1/(N+1) (lab 22). Whatever the
  algorithm, keep an override table to pin, quarantine or test specific keys
  (lab 23); full per-key mapping tables need read-your-writes on the mapping.

- **Migration and shard changes move state, not just routes.** Moving a tenant
  between cells is clone (non-authoritative copy) → catch up the delta written
  meanwhile → flip authority → redirect → forget the old copy; skipping the
  catch-up loses writes made during the copy (lab 25). Shrinking or enabling a
  tenant shard in Mimir leaves old samples on former members, so reads must
  include the previous shard (lookback) until retention passes, or results go
  incomplete (lab 27).

- **Cells are also the deploy and drain unit.** Deploy one cell (or a small
  set) per wave and bake before the next, so a bad change first reaches 1/N of
  customers (lab 20). Slack silos services per AZ so an AZ is a cell and drains
  it by setting Envoy edge weights to 0 within minutes, undraining in 1% steps,
  using a mechanism that does not depend on the drained AZ (lab 28).

- **Measured lab (Python, the author's own, files not included): 30/30** — 28
  pairs and 1/28 impact, 730 billion Route 53 shards, Mimir overlap PMF, APF
  table reproduced (5 rows), hand-size trade-off, dealer distinctness/entropy
  limit, hash-mod reshuffle vs HRW ≤1 change, bounded-overlap search,
  zone-aware shards, retry inside shard vs fallback-to-any, identity flooding,
  whole-fleet deploy, cell share, modulo vs HRW churn, override, static
  stability, migration catch-up, whale split, shrink lookback, drain weights,
  recursive shards.

## Method

1. Name the isolation unit and confirm it is costly to create; decide what
   "impaired" means (crash, saturation, latency) and which layer fails.
2. Measure fleet size N, zones, peak per-tenant load and the largest tenant.
   Pick k so each shard has enough capacity and redundancy for its tenant, then
   compute C(N,k), the overlap PMF and, for heavy hitters, the coverage by
   e elephants. Write the expected impact numbers into the design.
3. Choose dealing: stable top-k / ring-based for stateful shards; a stateful
   searcher when a hard overlap bound is required; zone-aware dealing across
   AZs; recursive dealing for sub-tenants.
4. Make clients and balancers retry, hedge or fail over only within the
   tenant's shard members; on whole-shard impairment, isolate the tenant to
   quarantine capacity and alert instead of widening the shard.
5. If deploys, config or shared dependencies are the failure source, add cells:
   choose the partition key, max cell size, mapping algorithm plus override
   table, and the cell count from the tolerable per-cell impact.
6. Build the router thin and statically stable: in-memory mapping refreshed
   asynchronously, no per-request control-plane calls, per-cell dispatch
   isolation, cross-cell traffic through the router.
7. Implement migration from day one (clone, catch up, flip, redirect, forget)
   and start with at least two cells; treat the existing stack as cell zero.
8. Change shard sizes with read lookback over old and new members; deploy and
   drain cell by cell with a mechanism outside the cell being drained.
9. Prove with tests: poison tenant on k workers (others survive via in-shard
   retry), fallback-to-any regression, overlap distribution vs computed PMF,
   resize churn, AZ loss per shard, control-plane outage with router up,
   migration under concurrent writes, shard shrink reads, and first-wave
   deploy exposure.

## Boundaries and failure modes

Common failures: shuffle shards with clients that retry fleet-wide; sharding on
free or attacker-controlled identities; k chosen by feel instead of overlap
math; hash-mod dealing for stateful shards so every resize reshuffles tenants;
shards that land entirely in one AZ; treating shuffle sharding as protection
against bad deploys or shared-dependency outages; a "thin" router that grows
business logic or calls the control plane per request; cells that call each
other directly; no max cell size, so a whale outgrows its cell with no
migration path; migrations that flip before catching up; shrinking tenant shards
without read lookback; and deploying all cells at once. Shuffle sharding and
cells limit scope of impact; they do not make an individual tenant's shard more
available, and they cost utilisation (more slack per shard or cell).

Completion means the isolation unit and its cost are explicit; k, N and the
computed impact and overlap numbers are recorded; retries stay inside shards;
dealing is stable and zone-aware where state lives; cells (if used) have a
partition key, max size, override table, statically stable router and tested
migration; and the lab-style failure tests pass.
