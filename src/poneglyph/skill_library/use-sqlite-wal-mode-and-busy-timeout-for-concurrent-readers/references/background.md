# Use SQLite WAL mode and busy_timeout for concurrent readers: background

## Notes
`WAL` (verified active on SQLite 3.51.3+ or patched 3.50.7/3.44.6) + `busy_timeout` + `BEGIN IMMEDIATE` + explicit `synchronous` choice gives fast concurrent reads alongside predictable single-writer behavior.

## Result format
A clean per-connection SQLite initialization block, `BEGIN IMMEDIATE` write pattern, and safe WAL backup procedure.

## Failure cases
- `SQLITE_BUSY` still happens under write bursts: verify EVERY write transaction uses `BEGIN IMMEDIATE` (not deferred `BEGIN`) and serialize heavy writes through a single writer queue if needed.
- `app.db-wal` grows to gigabytes: hunt down a leaked open read transaction/cursor that never finished or committed, which blocks checkpointing.

## Sources (checked 2026-12-23)
- SQLite Official Documentation: Write-Ahead Logging (WAL) (https://www.sqlite.org/wal.html)
- SQLite Official Documentation: PRAGMA `synchronous` & Transaction Locking (https://www.sqlite.org/pragma.html#pragma_synchronous)
