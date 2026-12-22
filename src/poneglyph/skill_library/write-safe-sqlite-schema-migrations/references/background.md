# Write safe SQLite schema migrations: background

## Notes
SQLite's ALTER TABLE is deliberately limited.

## Result format
Migration list, old/new user_version, check results.

## Failure cases
- foreign_key_check returns rows: fix orphan data before COMMIT.
- database is locked: close other connections first.

## Sources (checked 2026-12-21)
- SQLite, ALTER TABLE (sqlite.org/lang_altertable.html)
- SQLite, PRAGMA statements (sqlite.org/pragma.html)
- Primary guidance reference: https://sqlite.org/lang_altertable.html
