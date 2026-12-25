---
name: paginate-with-keyset-cursors
description: "Return collections in pages that stay fast at any depth and do not duplicate or skip rows under concurrent writes: choose a unique sort key, a seek predicate with a matching index, an opaque validated cursor, a page-size contract, and tests that walk every page while data changes. Use for REST, RPC or GraphQL list endpoints, infinite scroll, exports, sync clients, or batch jobs walking large tables, or when deep OFFSET pages are slow or users see repeats. Gives the traps models usually miss: a tie-breaker column, row-value comparison and index order, timestamp precision lost in cursor round-trips, NULLs in sort columns, mutable sort keys, MySQL row-constructor index use, limit plus one for has-more, cursors bound to their filters."
metadata:
  version: "1.0.2"
  tags: "pagination, paginate, paging, keyset-pagination, keyset, seek-method, cursor-pagination, cursor-based-pagination, opaque-cursor, page-token, next-page-token, next-cursor, continuation-token, offset-pagination, limit-offset, offset-is-slow, deep-pagination, deep-page-slow, page-number, jump-to-page, infinite-scroll, load-more, feed-pagination, timeline-pagination, duplicate-results-across-pages, missing-rows-between-pages, page-drift, deterministic-order, stable-sort, tie-breaker, tiebreaker, unique-sort-key, composite-cursor, row-value-comparison, row-constructor, tuple-comparison, nulls-first, nulls-last, nullable-sort-column, mixed-sort-direction, backward-pagination, previous-page, before-after-cursor, relay-connections, graphql-connections, pageinfo, hasnextpage, first-after, last-before, aip-158, page-size, max-page-size, has-more, limit-plus-one, total-count, count-star, estimated-count, cursor-tampering, cursor-signing, cursor-expiry, cursor-versioning, mutable-sort-key, updated-at-sort, sort-by-score, snapshot-pagination, timestamp-precision, microseconds-milliseconds, collation-order, sharded-pagination, multi-shard-cursor, batch-iteration, iterate-large-table, export-all-rows, backfill-batches, chunked-processing, index-for-order-by, list-endpoint, rest-list-api, seek-method, row-value-comparison, relay-connections, cursor-encoding, timestamp-precision"
  requires: "code-reading, test-execution"
  example-task: "Our orders list endpoint uses page and per_page with LIMIT/OFFSET sorted by created_at DESC. Deep pages take seconds, the mobile infinite scroll shows the same orders twice when new ones arrive, and the nightly export sometimes misses rows. Redesign the pagination so it is fast and complete."
  resources: "references/keyset-recipes.md, references/background.md"
  status: "verified"
  verified-by: "compared order, seek predicates, NULL handling, cursor and page-size rules with Markus Winand (Use The Index, Luke), Google AIP-158, Slack's pagination article, the Relay connection spec and the PostgreSQL and MySQL docs; ran the predicates on SQLite 3.50.4 with an own data set"
  sources-checked: "2026-12-25"
  basis: "previous library text (Winand, Use The Index, Luke)"
  not-checked: "MySQL 8.x optimizer handling of row constructors per minor version; the row counts of the original SQLite 3.46 run (68; 86 and 52) were not reproduced exactly, the same effects were"
---

# Paginate with keyset cursors

Inputs: the query with filters and required order, schema and indexes, how
fast rows change and which columns change, consumers (UI, SDKs, sync jobs)
and whether they need totals, page numbers or backward paging. Output: sort
key, seek predicate and index, cursor format and validation, page-size
contract, tests.

## Decision rules

- The sort key must be unique: append a tie-breaker (`id`) to any non-unique column, or rows with equal values are skipped or repeated.
- Seek with a row-value comparison in the same direction as the index: `WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC LIMIT n+1` with an index on `(created_at DESC, id DESC)` (plus leading equality filter columns). Mixed directions (one ASC, one DESC) need an index with the same mixed order or an expanded OR predicate.
- MySQL may not use an index for row constructors in every version; check the plan and use the expanded form `a < x OR (a = x AND id < y)` if needed.
- Precision: the cursor must carry the exact stored value. Postgres timestamps have microseconds; JavaScript `Date` has milliseconds, so a cursor built through `Date` repeats or skips rows. Encode the raw value as a string, or use a monotonic id.
- NULLs in a sort column break the comparison; make the column NOT NULL, coalesce consistently in both ORDER BY and predicate (with a matching expression index), or sort NULLs as a separate segment.
- Mutable sort keys (`updated_at`, score) move rows between pages; prefer immutable keys, or accept and document it; sync clients need a change feed instead.
- Fetch `limit + 1` rows to know whether a next page exists; avoid `COUNT(*)` per page on large tables (offer an estimate or a separate endpoint).
- Cursor: opaque (base64url of a small JSON with sort values, direction and a version), tied to the filters and sort it was issued for, validated on input, and signed (HMAC) if tampering matters. Reject cursors whose filters do not match the request.
- Page size: default and hard maximum; clamp silently or return 400, but document which.
- Backward pages: invert the comparison and order, then reverse the result. GraphQL: follow the Relay connection shape (`first/after`, `last/before`, `pageInfo`).
- Batch jobs walking a table use the same seek on the primary key, never OFFSET.

## Method

1. Fix the order the product needs; add the tie-breaker; design the index and check the plan with production-like data.
2. Define the cursor format, validation and signing; define page-size limits.
3. Implement forward and backward seeks; fetch limit + 1.
4. Test with [keyset recipes](references/keyset-recipes.md): walk all pages while inserting and deleting rows (no duplicates, no skips of rows that existed throughout), equal sort values, NULLs, tampered and mismatched cursors, maximum page size, deep pages with stable latency.

Background: [background](references/background.md).

## Boundaries

Index tuning in general: SQL index skill. Changing a list contract for
existing clients: API contracts skill. Done when every page query is an
index seek and the concurrent-write walk passes.
