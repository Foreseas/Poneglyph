# Profile SQL queries with EXPLAIN ANALYZE: background

## Notes
Huge actual loops × tiny-looking per-loop ms often explains 95 % of total query runtime.

## Result format
Before/after EXPLAIN (ANALYZE, BUFFERS) text, key bottleneck node, row-estimate ratio, buffer/temp counts and exact fix applied.

## Failure cases
- Query stays slow despite adding an index: planner chose Seq Scan based on cost model (high fraction of table pages fetched, not a fixed percentage cutoff), column type mismatch (`int` vs `text`), or stale statistics (`ANALYZE`).
- Heavy external merge disk sort appears: narrow SELECT columns/LIMIT earlier or verify if an index matching ORDER BY avoids sorting altogether.

## Sources (checked 2026-12-22)
- PostgreSQL official Using EXPLAIN documentation (postgresql.org/docs/current/using-explain.html)
- Markus Winand, Use The Index, Luke (use-the-index-luke.com)
- Primary guidance reference: https://www.postgresql.org/docs/current/using-explain.html
