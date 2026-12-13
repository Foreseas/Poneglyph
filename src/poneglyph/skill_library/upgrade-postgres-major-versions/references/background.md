# Upgrade PostgreSQL across major versions: result format and failure cases

## Result format

Report timings, object inventory, marker or upgrade logs, counts, key-range checksums, sequence checks and read-only smoke tests. Verify replication and latency before admitting writes. Reconcile retained slots after sign-off to stop WAL growth.

## Failure cases

- Before new writes, if validation fails, stop and isolate the target and resume the intact source for copy or logical mode.
- After new writes, fail back only after validated reverse replay or reconciliation. Otherwise keep writers fenced and repair forward. Never run two independent writable primaries.

## Sources

- [PostgreSQL 18 pg_upgrade modes and post-upgrade tasks](https://www.postgresql.org/docs/18/pgupgrade.html)
- [Logical replication setup](https://www.postgresql.org/docs/18/logical-replication-quick-setup.html)
- [Publisher and subscriber capacity](https://www.postgresql.org/docs/18/logical-replication-config.html)
- [Replica identity](https://www.postgresql.org/docs/18/logical-replication-publication.html)
- [Logical replication restrictions](https://www.postgresql.org/docs/18/logical-replication-restrictions.html)
- [Table synchronization states](https://www.postgresql.org/docs/18/catalog-pg-subscription-rel.html)
- [Sequence state](https://www.postgresql.org/docs/18/functions-sequence.html)
- [PostgreSQL 18 initdb defaults](https://www.postgresql.org/docs/18/app-initdb.html)
- [Subscription authentication](https://www.postgresql.org/docs/18/sql-createsubscription.html)
- [libpq TLS verification](https://www.postgresql.org/docs/18/libpq-ssl.html)
- [Logical replication privileges](https://www.postgresql.org/docs/18/logical-replication-security.html)
