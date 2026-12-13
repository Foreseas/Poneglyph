# Engine DDL pitfalls

Reference for the migrate-live-schemas skill. Sources read 2026-12-12:
PostgreSQL current documentation (ALTER TABLE, CREATE INDEX), and the
ankane/strong_migrations README (checks for Postgres, MySQL and MariaDB).
Behaviour changes between major versions; check the server version first.
Version facts: the `SET NOT NULL` scan skip with a valid CHECK is new in PostgreSQL 12 (release notes); `ADD COLUMN` with a constant default avoids a rewrite from 11; `NOT VALID` also accepts not-null constraints in the newest releases (check your version's ALTER TABLE page).

## Postgres

| Change | Blocking form | Safe form |
| --- | --- | --- |
| Add index | `CREATE INDEX` blocks writes | `CREATE INDEX CONCURRENTLY`, outside a transaction; on failure an INVALID index remains, drop it and retry |
| Drop index | `DROP INDEX` takes ACCESS EXCLUSIVE | `DROP INDEX CONCURRENTLY` |
| Unique constraint | `ADD UNIQUE` builds the index under lock | unique index concurrently, then `ADD CONSTRAINT name UNIQUE USING INDEX idx` |
| Foreign key | `ADD FOREIGN KEY` checks all rows under lock on both tables | `ADD CONSTRAINT ... NOT VALID`, then `VALIDATE CONSTRAINT` |
| Check constraint | `ADD CHECK` scans under lock | `NOT VALID`, then `VALIDATE CONSTRAINT` |
| NOT NULL | `SET NOT NULL` scans under ACCESS EXCLUSIVE | PostgreSQL 12+: `CHECK (col IS NOT NULL) NOT VALID`, `VALIDATE CONSTRAINT`, then `SET NOT NULL` in a separate statement (scan skipped), then drop the check. PostgreSQL 11 and earlier: the scan always happens; keep the validated CHECK as the rule or use a window |
| Column with default | volatile default rewrites the table | add without default, `SET DEFAULT`, batch backfill; constant defaults are fine from 11 |
| Type change | most changes rewrite the table and indexes | new column, dual-write, backfill, switch, drop |
| Rename column or table | instant, but breaks running code | expand-contract with a view or both columns |
| Any DDL | waits behind long transactions, queue builds behind it | `SET lock_timeout = '5s'`, retry; check `pg_stat_activity` for old transactions first |

Find invalid indexes: `SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;`

## MySQL and MariaDB

| Change | Pitfall | Safe form |
| --- | --- | --- |
| Any ALTER (MySQL) | server may choose COPY, which blocks writes | `ALGORITHM=INSTANT` alone (only `LOCK=DEFAULT` allowed with it) or `ALGORITHM=INPLACE, LOCK=NONE`; the statement fails rather than block. MariaDB has its own algorithm matrix: read its page |
| Index with `LOCK=SHARED` or `EXCLUSIVE` | blocks writes or reads | default or `LOCK=NONE` |
| Column with an expression default | can force a copy | add the column, then backfill |
| Large copying change | long replica lag | gh-ost or pt-online-schema-change, throttled on lag |

## ORM notes

- Rails: `ignored_columns` before `remove_column`; `disable_ddl_transaction!` for concurrent indexes; strong_migrations recommends `lock_timeout` 10 s and a long `statement_timeout` for the migration role.
- Django: `AddIndexConcurrently` in `django.contrib.postgres.operations` needs `atomic = False` on the migration.
