---
name: design-shuffle-sharding-and-cells
description: "Limit the blast radius of one tenant, poison request, attack target or bad deploy to a computable fraction of the fleet: assign each tenant a small random shard of workers (shuffle sharding) or a whole independent cell, keep client retries inside that shard, route through a thin cell router, and deploy in cell waves. Use when one customer or request can crash or saturate a shared multi-tenant fleet, or when reviewing tenant shard-size settings, Kubernetes API Priority and Fairness queues and handSize, Route 53 Infima, or a move to cells. Gives the math and traps models usually miss: combinations C(n,k) and overlap odds, load balancer retries that spread a poison request, the largest tenant must fit a cell, sticky routing state, and cell-by-cell deploys."
metadata:
  version: "1.0.3"
  tags: "shuffle-sharding, shuffle-shard, virtual-shard, cell-based-architecture, cellular-architecture, cells, cell-router, cell-routing, cell-partition, partition-key, cell-sizing, max-cell-size, cell-placement, cell-migration, cell-zero, blast-radius, scope-of-impact, fault-isolation, fault-isolation-boundary, workload-isolation, tenant-isolation-compute, noisy-neighbor, poison-pill, poison-request, ddos-isolation, route53-infima, infima, StatefulSearchingShuffleSharder, SimpleSignatureShuffleSharder, lattice, zone-aware-sharding, az-independence, az-drain, siloing, static-stability, control-plane-data-plane, api-priority-and-fairness, apf, handSize, queueLengthLimit, mouse-elephant, fair-queuing, mimir-shuffle-sharding, tenant-shard-size, shard-size-lookback, recursive-shuffle-sharding, override-table, deployment-waves, one-box, hypergeometric-overlap, n-choose-k, blast-radius, infima, api-priority-and-fairness, cell-router, poison-request"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our multi-tenant API runs on 40 identical workers behind one load balancer; last month one tenant's malformed import request crashed workers one after another as the balancer retried it, and the whole fleet went down. Design tenant-to-worker isolation so a poison or flooding tenant can only hurt a small, computable fraction of other tenants, decide whether we also need share-nothing cells with a thin router, and specify the routing, retry, migration and deploy rules plus tests that prove the blast radius."
  resources: "references/shuffle-sharding-cells-tables.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (AWS shuffle sharding and cell-based architecture papers); Kubernetes APF queuing fields from general knowledge, not re-read in this pass"
  not-checked: "exact tenant shard-size flag names in Grafana Mimir, Cortex and Loki"
---

# Design shuffle sharding and cells

Inputs: isolation unit (tenant, account, API key), fleet size and zones,
client and load balancer retry behaviour, per-tenant state, largest tenant
size, deploy pipeline. Output: shard or cell layout with impact math,
routing state and its home, retry rules, placement and migration procedure,
deploy waves, failure-injection tests.

## Decision rules

- Compute the scope: with n workers and shard size k there are C(n,k) shards; 8 workers and k=2 give 28 shards, so a poison tenant takes out 2 of 8 workers and fully overlaps another tenant's shard with probability 1/28. Larger n and k grow combinations fast (100 workers, k=5: about 75 million).
- Retries must stay inside the tenant's shard. A load balancer or client that retries a crashing request on any healthy host spreads the poison to the whole fleet; configure retries per shard, cap them, and quarantine request fingerprints that crash workers.
- Clients should try the members of their shard (with timeouts) so one bad worker in the shard is tolerated; that is where shuffle sharding gets its availability.
- Cells: full independent stacks (compute, data, queues) behind a thin router that only maps tenant to cell. The router holds no business logic and must survive cell failures; cache the mapping.
- The largest tenant must fit inside one cell with headroom; otherwise it needs its own cell or the cell size is wrong.
- Placement is sticky and stored durably; moving a tenant is a migration (copy, dual-run, cut over, drain), not a hash change. Avoid hash-mod-N placement that reshuffles tenants when cells are added.
- Deploy in waves: one cell (or one canary cell), bake, then a few, then the rest; never all cells at once, and stop automatically on cell SLO regressions.
- Kubernetes API Priority and Fairness applies shuffle sharding to flows: `queues` and `handSize` in a priority level's queuing config set how many queues each flow may use; raise handSize only with more queues.
- Shared dependencies (one database, one control plane, one DNS) defeat cells; list them and isolate or accept explicitly.

## Method

1. Pick the isolation unit; compute shard combinations or cell count and size.
2. Design routing state, its storage and caching; define retries per shard.
3. Write placement and migration procedures; size for the largest tenant.
4. Define deploy waves with automatic stops.
5. Test: a poison tenant crashes only its shard; a cell outage affects only its tenants; a deploy halts after a bad first wave. Tables in [shuffle sharding and cells tables](references/shuffle-sharding-cells-tables.md).

Background: [background](references/background.md).

## Boundaries

In-process compartments: bulkheads skill. Per-client quotas: rate limits
skill. Stage gates: progressive rollouts skill. Done when impact of one
tenant or deploy is bounded by design and shown in failure tests.
