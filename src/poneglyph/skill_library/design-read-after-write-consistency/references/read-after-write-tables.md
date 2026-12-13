# Read-after-write consistency tables

Supporting tables for `design-read-after-write-consistency`. Core guidance is in
`SKILL.md`; open this file when choosing a mechanism, mapping vendor APIs, or
writing lag/failover tests.

## Ownership vs sibling skills

| Concern | Owner |
|---|---|
| Session guarantees (RYW, monotonic reads/writes, writes-follow-reads), causal tokens, sticky-primary, LSN/GTID waits, vendor session/strong read APIs, async failover RPO for acknowledged writes, cache fill from lagging replicas after write | design-read-after-write-consistency |
| Cache key delete vs set, leases, stampede, TTL as backstop | design-cache-invalidation |
| Commit-log / Debezium / outbox event pipelines | design-change-data-capture, design-transactional-outbox |
| Who is the writer / fencing | design-leader-election, design-distributed-locks |
| Safe retry of the write | design-idempotency-keys |

## Session guarantees (Terry et al. 1994)

| Guarantee | Client-visible rule | Typical enforcement |
|---|---|---|
| Read-Your-Writes | Reads see the session's earlier writes | Sticky writer, wait for write token, strong/session read API |
| Monotonic Reads | Later reads never omit writes a prior read saw | Pin replica, or require replica ≥ last read token |
| Writes-Follow-Reads | New writes are ordered after observed writes | Attach read token as causal dependency on write |
| Monotonic Writes | Session writes apply in issue order | Single writer path or sequenced tokens per session |

## Mechanism choice

| Mechanism | Pros | Cons / watch-outs |
|---|---|---|
| Sticky-primary after write | Simple; no LSN plumbing | Load on primary; window vs lag mismatch; weak once expired |
| LSN wait (PostgreSQL `WAIT FOR` / poll `pg_last_wal_replay_lsn`) | Keeps reads on replicas; precise | Needs timeout; only `standby_replay` = visible; promotion aborts wait |
| GTID wait (`WAIT_FOR_EXECUTED_GTID_SET`) | Works across channels; OK-packet GTID | Timeout returns 1; track `SESSION_TRACK_GTIDS` |
| Causal / session token route | Portable across stores; multi-tab merge = max | Must persist token; poolers drop connection affinity |
| DynamoDB `ConsistentRead` | Per-request strong on table/LSI | 2× RU; GSI/stream still eventual |
| Aurora `aurora_replica_read_consistency` | EVENTUAL / SESSION / GLOBAL knobs | SESSION ≠ global freshness; waits add latency |
| Cosmos Session (default) | RYW + monotonic reads with token | Token must follow the user; weaker than Strong/Bounded |
| Primary-only for critical reads | Correctness simple | No read scale for that path |

## Vendor quick map

| System | Write position | Read wait / strong option |
|---|---|---|
| PostgreSQL async standby | Commit / insert LSN | `WAIT FOR LSN … MODE standby_replay`; or app poll replay LSN |
| MySQL / MariaDB GTID | GTID in OK packet | `WAIT_FOR_EXECUTED_GTID_SET(set, timeout)` |
| Amazon Aurora MySQL | Writer VDL / forwarding | `aurora_replica_read_consistency` = SESSION or GLOBAL |
| Amazon DynamoDB | Durably persisted on 200 | `ConsistentRead=true` (table/LSI); GSI eventual |
| Azure Cosmos DB | Session token per write | Consistency level Session (default) or stronger |
| Cache + SQL replica | Same as DB write LSN/version | Marker / min-version → fill from primary |

## Failure schedules to test

| Schedule | Expected safe outcome |
|---|---|
| Write primary, immediate read on lagging replica, no policy | Stale or missing (documents the bug) |
| Same with sticky or wait or token | Sees own write |
| Read fast replica then slow replica without token | Monotonic-reads violation |
| Same with token / pin | Second read uses primary or waits; never older |
| Wait with injected lag > budget | Timeout → primary (or explicit error), not hang |
| Invalidate cache, miss fills from lagging replica | Stale re-cached (bug); with marker → primary value |
| Primary ACK with WAL not on standby, then failover | Acknowledged value gone (async RPO); sync path retains |
| Two tabs with different tokens merged | Component-wise max token; both see latest write |

## Primary sources

- Terry, Demers, Petersen, Spreitzer, Theimer, Welch, "Session Guarantees for Weakly Consistent Replicated Data", PDIS 1994 (four guarantees; availability trade-off).
- PostgreSQL documentation: Log-Shipping Standby Servers; `WAIT FOR` / `WAIT` (standby_replay for read-your-writes); Asynchronous Commit (RPO implications).
- MySQL Reference Manual: `WAIT_FOR_EXECUTED_GTID_SET`; session tracker / `SESSION_TRACK_GTIDS` (OK packet GTIDs).
- Amazon DynamoDB Developer Guide, "Read consistency" (`ConsistentRead`; GSI/stream eventual; global table MREC/MRSC).
- Amazon Aurora User Guide, "Read consistency for write forwarding" (`aurora_replica_read_consistency` EVENTUAL/SESSION/GLOBAL).
- Azure Cosmos DB, "Consistency levels" (Strong, Bounded staleness, Session, Consistent prefix, Eventual); session token carriage.
- Nishtala et al. / Facebook memcache scaling (replica/marker patterns for post-write fills) — via cache-invalidation skill cross-link.
- AWS / PostgreSQL discussions on synchronous_commit `remote_apply` vs async failover write loss.

## Lab

Python package under `labs/ryw-lab` (`replica.py`, `test_ryw.py`): 25 tests covering RYW miss, sticky, LSN wait + timeout, token, monotonic hop, cache re-poison + marker, async failover, shared session token, Dynamo-style eventual vs strong, lag math, sticky expiry, GSI staleness, round-robin vs pin.
