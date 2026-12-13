# Shuffle sharding and cells tables

Supporting tables for `design-shuffle-sharding-and-cells`. Core guidance is in
`SKILL.md`; open this file when sizing shards or cells, choosing a dealing or
mapping algorithm, or writing blast-radius tests.

## Ownership vs sibling skills

| Concern | Owner |
|---|---|
| Tenant-to-worker shuffle shards, overlap math, cells, cell router, cell migration, cell-scoped deploys and drains | design-shuffle-sharding-and-cells |
| Per-dependency semaphores / thread pools inside one process | design-bulkheads |
| Ring, rendezvous, jump, Maglev key placement | design-consistent-hashing |
| Per-client quotas and admission | design-rate-limits |
| Queue bounds, credit flow, LIFO under overload | design-backpressure-and-bounded-queues |
| Tenant data isolation (RLS, silo/bridge/pool) | isolate-multi-tenant-data |
| Percent rollouts, bake times, automatic rollback | stage-progressive-rollouts |
| Poison messages on queues, DLQ redrive | design-dead-letter-and-poison-messages |

## Isolation options compared

| Option | Shares | Contains | Does not contain | Impact of one bad tenant |
|---|---|---|---|---|
| One shared fleet | everything | nothing | everything | 100% |
| Plain sharding (N/k fixed shards) | workers within a shard | tenant-triggered faults | bad deploys, shared deps | k/N of tenants |
| Shuffle sharding (k of N per tenant) | individual workers | tenant-triggered faults, DDoS on one tenant | bad deploys, shared deps, cheap-identity floods | ~1/C(N,k) fully; partial overlap survives with in-shard retry |
| Cells (share-nothing copies) | only the router | tenant faults, bad deploys per wave, cell-local deps | router bugs, global control-plane changes pushed everywhere | 1/cells |
| Cells + shuffle sharding inside | workers within a cell | both of the above | router | 1/cells × ~1/C(n,k) |

## Combinatorics quick reference (lab-verified)

| N | k | C(N,k) | Note |
|---|---|---|---|
| 8 | 2 | 28 | AWS example; 7× better than 4 fixed shards |
| 50 | 4 | 230,300 | Mimir example; P(no overlap)=70.9%, one=26.4%, two=2.7%, three=0.08%, all=0.0004% |
| 2048 | 4 | ~7.30 × 10^11 | Route 53 virtual name servers; overlap capped at 2 by stateful search |

Overlap of two random shards: P(j) = C(k,j)·C(N−k,k−j) / C(N,k).

## Kubernetes APF mouse-squish probability (reproduced by lab DP)

| handSize | queues | 1 elephant | 4 elephants | 16 elephants |
|---|---|---|---|---|
| 12 | 32 | 4.43e-09 | 0.114 | 0.994 |
| 10 | 64 | 6.60e-12 | 4.56e-04 | 0.500 |
| 8 | 64 | 2.26e-10 | 4.89e-04 | 0.359 |
| 8 | 128 | 6.99e-13 | 3.41e-06 | 0.0275 |
| 6 | 1024 | 6.34e-16 | 8.09e-11 | 4.52e-07 |

Method: distribution of the union size after e random hands, then
P = Σ_u P(u)·C(u,hand)/C(queues,hand). Max queued requests of one flow =
handSize × queueLengthLimit.

## Dealing algorithms

| Algorithm | State | Resize behavior | Overlap guarantee | Use |
|---|---|---|---|---|
| Hash → k cards (k8s Dealer) | none | deck change reshuffles >80% of hands | probabilistic | in-memory queues, stateless workers |
| Top-k rendezvous (HRW) | node list | add: ≤1 member changes; remove non-member: 0 | probabilistic | stateful per-tenant shards |
| Ring-based shuffle shard (Mimir/Cortex) | ring tokens | ≤1 instance per tenant shard changes (docs) | probabilistic | ingesters, store-gateways |
| Stateful searching (Infima) | assignment store | explicit | hard cap on shared members | DNS / high-value isolation |
| Zone-aware (Lattice) | zones + nodes | per zone | ≥1 member in every zone | survive AZ loss |
| Recursive | outer shard | per layer | per layer | customer's customers |

## Cell design checklist of mechanisms

| Element | Rule | Failure if ignored |
|---|---|---|
| Partition key | In nearly every call; matches service grain | scatter-gather everywhere, cross-cell coupling |
| Max cell size | Testable at full scale; under quotas; whale gets composite key | scaling cliffs; whale cannot move |
| Mapping | Modulo (even, high churn) / consistent (low churn) / full table (flexible, RYW on table) / prefix-range | mass rebalancing on cell add |
| Override table | Pin, quarantine, test specific keys | no fast way to isolate a hot key |
| Router | Thin, cached mapping, no business logic, per-cell dispatch isolation | router becomes the shared failure |
| Control plane | Provision, place, migrate; may be down without data-plane impact | outage spreads from control plane |
| Migration | Clone → catch up → flip → redirect → forget | lost writes or split authority |
| Deploy | Wave by cell, bake, roll back | 100% exposure to bad change |
| Drain | Weight to 0 from outside the cell, 1% undrain probe | cannot mitigate gray failures |

## Primary sources

| Source | Used for |
|---|---|
| AWS Builders' Library, "Workload isolation using shuffle-sharding" (Colm MacCárthaigh) — https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/ | 8-worker example, 1/28, Route 53 2048/4, overlap ≤2, recursive shuffle sharding |
| AWS Architecture Blog, "Shuffle Sharding: Massive and Magical Fault Isolation" — https://aws.amazon.com/blogs/architecture/shuffle-sharding-massive-and-magical-fault-isolation/ | original pattern write-up |
| AWS Well-Architected, "Reducing the Scope of Impact with Cell-Based Architecture" (2023) — https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html | cells, router, partition, sizing, placement, migration, deployment, control/data plane, best practices |
| awslabs/route53-infima — https://github.com/awslabs/route53-infima | SimpleSignature vs StatefulSearching sharders, Lattice zone awareness |
| Kubernetes docs, API Priority and Fairness — https://kubernetes.io/docs/concepts/cluster-administration/flow-control/ ; k8s.io/apiserver pkg/util/shufflesharding | handSize/queues table, dealer, 60-bit entropy limit |
| Grafana Mimir, "Configure shuffle sharding" — https://grafana.com/docs/mimir/latest/configure/configure-shuffle-sharding/ | 50/4 overlap numbers, stability/consistency/zone properties, shrink lookback |
| Slack Engineering, "Slack's Migration to a Cellular Architecture" (2023) — https://slack.engineering/slacks-migration-to-a-cellular-architecture/ | AZ siloing, drain via Envoy weights, 1% undrain |
| AWS Builders' Library, "Static stability using Availability Zones" and "Reliability, constant work, and a good cup of coffee" | statically stable data plane, thin constant-work router |
