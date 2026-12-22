---
name: write-safe-sqlite-schema-migrations
description: "use this when an application stores data in SQLite and you need to change the schema safely: user_version tracking, transactional migrations, the documented table-rebuild procedure for unsupported ALTERs, foreign key checks and backups. Not for concurrency tuning (see handle-sqlite-concurrency)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "sqlite, database-migrations, schema, data-safety, backend"
  example-task: "Change a column type and add a NOT NULL constraint in a SQLite database shipped with a desktop app."
---
# Write safe SQLite schema migrations

## When to use / not
- Use for embedded SQLite apps.
- Not for locking issues (see handle-sqlite-concurrency).

## Steps
1. Track schema with PRAGMA user_version; run migrations in order from current+1 and bump the version inside the same transaction.
2. Back up first with VACUUM INTO 'backup-YYYYMMDD.db' (or the online backup API), never by copying an open file.
3. Wrap each migration in BEGIN IMMEDIATE ... COMMIT; on error roll back and stop.
4. Version-gate `ALTER TABLE` features: `ADD COLUMN` and `RENAME` are broadly supported, `DROP COLUMN` requires SQLite ≥3.35.0 (with restrictions), and `ALTER COLUMN` for `NOT NULL` requires SQLite ≥3.53.0—for unsupported type/constraint changes, rebuild (create new table, `INSERT ... SELECT`, drop old, rename new).
5. Around a rebuild: set `PRAGMA foreign_keys=OFF` outside the transaction before rebuilding, recreate all indexes/triggers/views, run `PRAGMA foreign_key_check` AND `PRAGMA integrity_check` **before `COMMIT`**, then re-enable `PRAGMA foreign_keys=ON`.
6. Test every migration on a copy of real production-size data.

## Pitfalls
- Copying the .db file while the app writes: corrupted backup (WAL not included).
- Forgetting indexes and triggers after a rebuild.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
