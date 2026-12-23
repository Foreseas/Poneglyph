# Configure Kafka consumer group rebalancing and DLQ topics: background

## Notes
Using static group membership (`group.instance.id`) during fast rolling deploys lets Kubernetes pods restart within `session.timeout.ms` without triggering any partition reassignment at all.

## Result format
Consumer config with CooperativeStickyAssignor/KIP-848, bounded `max.poll.records` vs `max.poll.interval.ms`, manual post-process commit + idempotent sink, structured DLQ routing with metadata headers, and lag/DLQ alerts.

## Failure cases
- Frequent `CommitFailedException` in logs—processing exceeded `max.poll.interval.ms` and the partition was reassigned; shrink `max.poll.records` or offload heavy I/O with pause/resume.
- DLQ fills silently with thousands of records—alert on any DLQ message count > 0 and inspect error headers before running replay.
- Strict per-key ordering required even on retries—do not divert individual records to an async retry topic if strict key order matters; pause the partition or fail fast to DLQ per business policy.

## Sources (checked 2026-12-23)
- Apache Kafka Official Consumer Configuration Reference (`max.poll.interval.ms`, `partition.assignment.strategy`): https://kafka.apache.org/documentation/#consumerconfigs
- Apache Kafka KIP-429 Incremental Rebalance Protocol (CooperativeStickyAssignor): https://cwiki.apache.org/confluence/display/KAFKA/KIP-429%3A+Kafka+Consumer+Incremental+Rebalance+Protocol
- Confluent — Error Handling Patterns in Kafka (Retry Topics & Dead Letter Queues): https://www.confluent.io/blog/error-handling-patterns-in-kafka/
