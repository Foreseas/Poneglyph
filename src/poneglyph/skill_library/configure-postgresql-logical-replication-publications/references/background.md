# Configure PostgreSQL logical replication publications: background

## Notes
PostgreSQL 15+ supports row filters (`WHERE (...)`) and column lists on publications, allowing PII redaction or tenant-scoped replication directly at the publisher.

## Result format
Active publication/subscription with `srsubstate = 'r'`, bounded `max_slot_wal_keep_size`, and monitored LSN lag.

## Failure cases
- Subscriber logs duplicate key conflict and stops applying—inspect `pg_stat_subscription_stats`, resolve the conflicting local row on the subscriber without blindly skipping transactions, and stop unintended writes to the subscriber.
- Slot becomes `lost` because `max_slot_wal_keep_size` was exceeded—re-initialize the subscription cleanly from a consistent snapshot (note: `ALTER SUBSCRIPTION ... REFRESH PUBLICATION` does NOT re-copy already-subscribed tables).
- Cutover hits sequence primary-key collisions—after pausing publisher writes, query exact current sequence values (`last_value` / `is_called`) on the publisher and synchronize each subscriber sequence via `setval()` before switching app writes.

## Sources (checked 2026-12-23)
- PostgreSQL Documentation Logical Replication Chapter: https://www.postgresql.org/docs/current/logical-replication.html
- PostgreSQL Documentation CREATE PUBLICATION: https://www.postgresql.org/docs/current/sql-createpublication.html
- PostgreSQL Documentation max_slot_wal_keep_size Parameter: https://www.postgresql.org/docs/current/runtime-config-replication.html
- PostgreSQL Documentation ALTER SUBSCRIPTION (REFRESH PUBLICATION): https://www.postgresql.org/docs/current/sql-altersubscription.html
