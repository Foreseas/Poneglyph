---
name: use-sqlalchemy-sessions-correctly
description: "Use this when SQLAlchemy code has DetachedInstanceError, stale data, connection leaks, lazy-load N+1 queries, or session sharing across threads/async tasks. Covers session-per-request scope, sessionmaker and context managers, expire_on_commit, eager loading strategies (selectinload), async sessions, and pool settings."
metadata:
  version: "1.0.1"
  tags: "sqlalchemy, orm-session, detachedinstanceerror, selectinload, async-session, python, connection-pool"
  example-task: "Our FastAPI app shares one global SQLAlchemy session; we see DetachedInstanceError after commits, N+1 queries, and connection pool timeouts. Fix session handling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use sqlalchemy sessions correctly

## Decision table

| Situation | Do |
| --- | --- |
| Web request | one session per request via dependency/context manager, closed in finally |
| Objects used after commit (serialization) | expire_on_commit=False, or copy needed data into DTOs before commit |
| Relationships in lists | selectinload/joinedload in the query; lazy='raise' to catch N+1 in dev |
| asyncio | AsyncSession per task, never shared concurrently; no lazy loading in async (use eager loads) |

## Commands and code

```python
SessionLocal = sessionmaker(engine, expire_on_commit=False)
def get_db():
    with SessionLocal() as s:
        yield s
stmt = select(Order).options(selectinload(Order.lines)).where(Order.customer_id == cid)
orders = db.scalars(stmt).all()
engine = create_engine(url, pool_size=10, max_overflow=5, pool_pre_ping=True, pool_recycle=1800)
```

## Pitfalls

- A Session is not thread-safe or task-safe; a global session corrupts state under concurrency.
- Accessing a lazy relationship after the session closed raises DetachedInstanceError.
- Lazy loading in async code raises MissingGreenlet errors.
- Forgetting to close sessions (in background jobs) leaks connections until the pool times out.
