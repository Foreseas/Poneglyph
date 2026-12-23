---
name: handle-sqlite-concurrency
description: "Use this when an app uses SQLite with more than one writer, threads or processes and sees 'database is locked' or SQLITE_BUSY. Covers WAL mode, busy_timeout, BEGIN IMMEDIATE for write transactions, connection-per-thread rules, checkpoint growth, and network filesystem dangers."
metadata:
  version: "1.0.1"
  tags: "sqlite, database-is-locked, wal-mode, busy-timeout, begin-immediate, concurrency, embedded-db"
  example-task: "Our Flask app on SQLite throws 'database is locked' under a handful of concurrent requests. Make it reliable."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle sqlite concurrency

## Decision table

| Situation | Do |
| --- | --- |
| Readers and a writer at the same time | PRAGMA journal_mode=WAL (persistent per database file) |
| Writers collide | PRAGMA busy_timeout=5000 on every connection |
| Read-then-write transactions | BEGIN IMMEDIATE so the write lock is taken up front instead of failing at upgrade |
| Database on NFS/SMB | do not; locking is unreliable, use a server database |

## Commands and code

```python
con = sqlite3.connect('app.db', timeout=5, isolation_level=None)
con.execute('PRAGMA journal_mode=WAL')  # needs SQLite 3.51.3+ (WAL-reset bug fix) or a patched build
con.execute('PRAGMA busy_timeout=5000')
con.execute('PRAGMA synchronous=NORMAL')  # consistent with WAL, but last commits may roll back on power loss; FULL for durability
con.execute('BEGIN IMMEDIATE'); ...; con.execute('COMMIT')
```

## Pitfalls

- A deferred transaction that starts with a read and later writes gets SQLITE_BUSY immediately (busy_timeout does not help the upgrade deadlock).
- Long-running readers stop WAL checkpoints and the -wal file grows; keep read transactions short.
- SQLite allows one writer at a time; it fits moderate write loads only.
- Python's sqlite3 default isolation_level opens transactions implicitly; set isolation_level=None and manage BEGIN yourself.
