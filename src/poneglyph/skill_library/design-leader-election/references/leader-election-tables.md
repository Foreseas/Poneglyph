# Leader election tables

Supporting tables for `design-leader-election`. Core guidance is in
`SKILL.md`; open this file when choosing a backend, sizing timings, or writing
failure tests.

## Ownership vs sibling skills

| Concern | Owner |
|---|---|
| Whether a leader is needed, its scope, election source, timing, step-down, hand-over, quorum layout, leadership observability | design-leader-election |
| Fencing token issue/carry/install/check, owner-checked release and renew, Redlock debate | design-distributed-locks |
| Mapping keys to owners without an election | design-consistent-hashing |
| SIGTERM drain, readiness, probes | design-graceful-shutdown-and-health-checks |
| Safe redrive of repeated operations | design-idempotency-keys |
| Timeouts and retries on coordination calls | design-backoff-and-timeouts |

## Mechanism choice

| Source | Epoch / token to fence with | Takeover signal | Watch out for |
|---|---|---|---|
| Kubernetes Lease (client-go leaderelection) | Not provided; add a counter bumped by conditional update, or fence through the resource | Record unchanged for LeaseDuration on the candidate's clock | Library explicitly does not fence; API server latency in large clusters; ReleaseOnCancel with work in flight |
| etcd concurrency.Election | Leader key create revision (`Election.Rev()`), cluster revision | Session lease expiry deletes the key; Observe streams changes | Session TTL is the failover time; a lost session means lost leadership |
| ZooKeeper / Curator | Sequence number of the leader znode, zxid | Ephemeral node removed on session expiry; watch predecessor | Herd effect if everyone watches the leader; orphan nodes after lost create replies; "lowest node" is not "knows it leads" |
| DynamoDB lock client / DB row lease | Add a monotonic counter in the same conditional write; the record version GUID is unordered | Same record version seen for a full lease | Background heartbeat thread; strongly consistent reads required |
| Embedded Raft | Term | Election timeout without heartbeat from leader | Fixed timeouts cause split votes; disruptive rejoin without PreVote; lease reads need CheckQuorum and bounded drift |
| Two-node heartbeat + STONITH | None | Missed heartbeats | Split brain or total outage on a lossy network; not a consensus protocol |

## Timing budget (client-go shaped)

| Quantity | Meaning | Rule |
|---|---|---|
| RetryPeriod (P) | Wait between acquire/renew attempts | RenewDeadline > 1.2 x P |
| RenewDeadline (R) | How long the leader retries renewing before it stops leading | R < LeaseDuration |
| LeaseDuration (L) | How long a candidate waits after the last observed change | L > R + P + cancellation latency, scaled for clock-rate skew |
| Margin | L - (R + P) at equal clock rates | Defaults 15/10/2 give about 3 s |
| Failover time | About L plus one P after a crash without release | Longer leases tolerate more skew and latency but fail over slower |

| Config (L/R/P s) | Margin | Lab result |
|---|---|---|
| 15/10/2 | 3 s | Safe at equal rates and with candidate clock 1.2x fast; overlap at 1.3x |
| 15/10/2 + 5 s cancellation tail | -2 s | 2 s overlap |
| 60/30/2 | 28 s | Safe with candidate clock 1.8x fast |
| 15/14/2 | -1 s | Passes client-go validation yet overlaps 1 s even with perfect clocks |

## Failure schedules to test

| Schedule | Expected safe outcome |
|---|---|
| Leader paused past lease (GC, SIGSTOP), candidate takes over, old leader resumes | Old leader's writes rejected by epoch check; no duplicate external effect |
| Leader partitioned from the store but not from resources | Leader stops acting within R + P of its own clock, before candidate's L elapses |
| Work thread hangs while heartbeat thread renews | Renewal stops or health gate fails; failover happens |
| Candidate clock runs fast / holder wall clock is offset | No takeover before a full locally measured lease |
| Crash between persist and announce | New leader finds the durable record and redrives idempotently |
| Crash between announce and persist | Must not exist; enforce persist-before-announce |
| Graceful shutdown with ReleaseOnCancel | Lease released only after all leader work has stopped |
| Partitioned Raft node rejoins with higher term | With PreVote the healthy leader stays |
| Leader isolated from majority | With CheckQuorum it steps down within one election timeout |

## Quorum sizing

| Voters | Failures tolerated | Note |
|---|---|---|
| 1 | 0 | No failover |
| 2 | 0 | Majority is 2; either failure stops progress |
| 3 | 1 | Minimum useful size |
| 4 | 1 | No gain over 3; more members to coordinate |
| 5 | 2 | Survives one planned plus one unplanned outage |

## Primary sources

- AWS Builders' Library, "Leader election in distributed systems" (leases, zero or two leaders, background heartbeat warning, durable-before-announce, audit trail, TLA+).
- Kubernetes client-go `tools/leaderelection` source documentation (no fencing guarantee, local timestamps, LeaseDuration/RenewDeadline/RetryPeriod rules and defaults, skew-rate ratio, ReleaseOnCancel warning, transition monitoring).
- Kubernetes documentation, "Leases" (coordination.k8s.io Lease, component leader election, lock release on exit gate).
- Apache ZooKeeper Recipes, "Leader Election" and "Locks" (EPHEMERAL|SEQUENTIAL, herd effect, GUID for lost creates, leader acknowledgment node).
- etcd `client/v3/concurrency` Election (Campaign, Proclaim, Resign, Observe, Rev).
- awslabs amazon-dynamodb-lock-client README, "How we handle clock skew" (relative lease duration, record version number).
- Burrows, "The Chubby lock service for loosely-coupled distributed systems", OSDI 2006 (primary election via lock file, sequencers, lock-delay, master lease).
- Ongaro and Ousterhout, "In Search of an Understandable Consensus Algorithm" (Election Safety, randomized election timeouts, broadcastTime << electionTimeout << MTBF); Ongaro thesis 9.6 Pre-Vote, as implemented in etcd raft (PreVote, CheckQuorum, ReadOnlyLeaseBased).
- Google SRE book, "Managing Critical State: Distributed Consensus for Reliability" (split-brain STONITH case, 2f+1 quorums, minimum three replicas).

## Counterexamples (lab-backed)

| Claim | Lab test |
|---|---|
| Defaults 15/10/2 validate and leave 3 s margin | test_core_defaults_validate_and_leave_three_second_margin |
| Fast candidate clock beyond the ratio overlaps | test_fast_candidate_clock_beyond_ratio_causes_overlap |
| Cancellation latency consumes the margin | test_cancellation_latency_eats_margin |
| Wall-clock comparison steals a live lease | test_wall_clock_comparison_steals_live_lease_under_skew |
| Background heartbeat holds the lease for a hung worker | test_background_heartbeat_keeps_lease_for_hung_worker |
| Watching the predecessor avoids the herd | test_watch_predecessor_avoids_herd |
| Two-node heartbeat failover yields two or zero leaders | test_two_node_heartbeat_failover_split_brain_or_total_outage |
| Randomized timeouts make split votes rare | test_randomized_timeouts_make_split_votes_rare |
| PreVote protects a healthy leader | test_prevote_stops_rejoining_node_from_deposing_leader |
| Announce-before-durable loses work | test_announce_before_durable_loses_work_on_crash |
| ReleaseOnCancel before work stops gives two leaders | test_release_before_work_finishes_creates_two_leaders |
| 15/14/2 passes validation but overlaps | test_renew_deadline_close_to_lease_overlaps_even_with_perfect_clocks |
