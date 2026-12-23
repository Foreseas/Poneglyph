---
name: write-integration-tests-with-testcontainers
description: "Use this when tests need a real database, broker or cache instead of mocks or a shared dev instance. Covers Testcontainers setup, container reuse across tests, wait strategies, migrations at startup, isolation via transactions or per-test schemas, CI Docker requirements, and speed tips."
metadata:
  version: "1.0.0"
  tags: "testcontainers, integration-testing, docker, test-database, pytest, junit, ci"
  example-task: "Our repository tests use SQLite in-memory but production is PostgreSQL; a JSONB query bug reached production. Switch to Testcontainers."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write integration tests with testcontainers

## Decision table

| Situation | Do |
| --- | --- |
| Real DB semantics needed | one PostgreSQL container per test session, same major version as production |
| Isolation per test | wrap each test in a transaction rolled back at the end, or TRUNCATE between tests |
| Slow startup locally | Testcontainers reuse (testcontainers.reuse.enable=true) for dev only |
| CI without Docker daemon | use Testcontainers Cloud or a docker-in-docker service |

## Commands and code

```python
import pytest
from testcontainers.postgres import PostgresContainer
@pytest.fixture(scope='session')
def pg():
    with PostgresContainer('postgres:16-alpine') as c:
        run_migrations(c.get_connection_url())
        yield c
# per-test: begin transaction in fixture, yield session, rollback
```

## Pitfalls

- Testing on SQLite or H2 instead of the real engine hides dialect, locking and type differences.
- Fixed host ports collide in parallel CI; use the mapped port the library reports.
- Pin image tags; latest changes behaviour between runs.
- Rollback-based isolation breaks if code under test commits itself; use truncation for those tests.
