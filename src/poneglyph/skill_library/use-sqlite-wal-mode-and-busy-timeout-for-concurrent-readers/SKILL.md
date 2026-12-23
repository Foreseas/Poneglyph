---
name: use-sqlite-wal-mode-and-busy-timeout-for-concurrent-readers
description: "use this when a web app, CLI, or desktop service backed by SQLite hits `SQLITE_BUSY: database is locked` errors under concurrent reads and writes and needs Write-Ahead Logging (`WAL`), `busy_timeout`, `BEGIN IMMEDIATE` write transactions, and proper checkpoint hygiene. Not for multi-host NFS/SMB shared network drives."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, sqlite, concurrency, performance, backend, configuration"
  example-task: "Configure a local SQLite web backend with `journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout=5000`, and `BEGIN IMMEDIATE` so concurrent readers never block writers."
---
# Use SQLite WAL mode and busy_timeout for concurrent readers

## When to use / not
- Use on almost every multi-threaded or multi-process local-disk SQLite deployment serving concurrent reads and writes.
- Never enable SQLite WAL mode across a network filesystem (NFS/SMB/EFS) where processes on different hosts share the file—WAL relies on local shared memory (`-shm`). For concurrent WAL workloads, run **SQLite 3.51.3+** (or a patched maintenance branch such as 3.50.7 / 3.44.6).

## Steps
1. **Enable and verify Write-Ahead Logging:** run `PRAGMA journal_mode = WAL;` and **check that the returned value is `wal`** (if it returns `delete` or another mode, WAL was not enabled).
2. **Set per-connection pragmas on EVERY opened connection:** run `PRAGMA busy_timeout = 5000;` (still handle residual `SQLITE_BUSY` retries in app code), `PRAGMA foreign_keys = ON;`, and choose durability explicitly: `PRAGMA synchronous = NORMAL;` is fast and survives app crashes but **can lose recent committed transactions on OS crash or power failure**—use `PRAGMA synchronous = FULL;` whenever committed power-loss durability is required.
3. **Start write transactions with `BEGIN IMMEDIATE` (NOT deferred `BEGIN`):** upgrading a deferred read transaction to a write lock throws `SQLITE_BUSY` (`SQLITE_BUSY_SNAPSHOT`) immediately without waiting for `busy_timeout`—if a deferred snapshot still hits `SQLITE_BUSY`, **ROLLBACK and restart the entire transaction** so it sees a fresh snapshot.
4. **Keep write transactions short and watch WAL file growth:** long-lived open read transactions prevent automatic WAL checkpoints (`wal_autocheckpoint = 1000` pages), causing the `-wal` file to grow huge; close read cursors promptly and periodically run `PRAGMA wal_checkpoint(TRUNCATE)` during quiet windows if needed.
5. **Back up WAL databases ONLY with the SQLite Online Backup API or `VACUUM INTO`:** never `cp app.db` while live writes happen — you risk splitting `-wal`/`-shm` state and corrupting the backup.

## Pitfalls
- Setting `busy_timeout` only on connection #1 and forgetting that `busy_timeout`, `foreign_keys`, and `synchronous` are **per-connection** pragmas in SQLite.
- Copying a live WAL `.db` file with plain `cp` without the `-wal` file or online backup API, silently losing recent commits or corrupting the copy.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
