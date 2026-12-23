# Eliminate N+1 ORM queries with eager or batch loading: background

## Notes
Each round-trip SQL query pays network, parser, and planner overhead; replacing per-row queries with batched loads materially reduces round-trip latency and DB CPU.

## Result format
Batch-bounded database query count (growing only per chunk boundary, not per row), guarded by CI query-count tests.

## Failure cases
- `IN (...)` list exceeds parameter limits (>65k): chunk batch keys into groups of 500–1,000 IDs.
- Lazy load still fires during serialization: enable strict/raise-on-lazy mode in test environments (`lazy='raise'`).

## Sources (checked 2026-12-23)
- SQLAlchemy Documentation: Working with ORM Related Objects (https://docs.sqlalchemy.org/en/21/tutorial/orm_related_objects.html)
- Django Documentation: `select_related` and `prefetch_related` (https://docs.djangoproject.com/en/stable/ref/models/querysets/#prefetch-related)
