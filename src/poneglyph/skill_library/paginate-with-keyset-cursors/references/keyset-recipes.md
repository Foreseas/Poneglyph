# Keyset recipes

Worked predicates and cursor shapes. `:x` are values decoded from the cursor.
The forward, mixed-direction, three-key, NULL, tie and backward examples
were checked against SQLite 3.46 (row values supported) with a
walk-all-pages script; PostgreSQL semantics are from its documentation.

## Choosing the order

| Product asks for | Total order to page on | Index |
|---|---|---|
| newest first | `created_at DESC, id DESC` | `(created_at, id)` scanned backward, or `(created_at DESC, id DESC)` |
| by name | `name, id` (database collation) | `(name, id)` with the same collation |
| by price then newest | `price ASC, created_at DESC, id DESC` | `(price ASC, created_at DESC, id DESC)` |
| within a tenant | `tenant_id = :t` filter, then `created_at, id` | `(tenant_id, created_at, id)` |

Equality filters go in front of the sort columns in the index. A
range filter in front of the sort columns makes the database sort again.

## Forward predicates

All columns ascending, engine indexes row values (PostgreSQL, Db2):

```sql
SELECT ... FROM t
WHERE tenant_id = :t
  AND (created_at, id) > (:created_at, :id)
ORDER BY created_at, id
LIMIT :page_size + 1;
```

All columns descending: flip to `<` and `DESC`.

Expanded form for engines without row-value index access, keeping a
redundant leading bound as the access predicate:

```sql
WHERE created_at >= :created_at
  AND NOT (created_at = :created_at AND id <= :id)
```

Mixed directions (`created_at DESC, id ASC`) must be expanded; a row value
here returns duplicates and loses rows (in the test, 86 rows returned, only
52 distinct, out of 100):

```sql
WHERE created_at <= :created_at
  AND (created_at < :created_at OR (created_at = :created_at AND id > :id))
ORDER BY created_at DESC, id ASC
```

Three keys, `price ASC, created_at DESC, id DESC`:

```sql
WHERE price >= :price
  AND (   price > :price
       OR (price = :price AND created_at < :created_at)
       OR (price = :price AND created_at = :created_at AND id < :id))
```

## Ties

Sorting on `created_at` alone with `created_at > :last` skips the tied
rows remaining after the page boundary: in the test with 100 rows sharing
10 timestamps, a walk returned 68 rows. With `>=` it repeats them and can
loop forever when a page is entirely ties. Adding `id` returned all 100
exactly once.

## NULLs

PostgreSQL row comparison stops at the first unequal or NULL pair and
returns unknown if that pair has a NULL, so rows are dropped. In the test
a nullable `score` walk stopped after the first page (10 of 100 rows).
Options, in order of preference:

1. Make the column NOT NULL with a meaningful default.
2. Page on `COALESCE(score, :sentinel)` and index that expression; the
   sentinel must sort where the product wants NULLs.
3. Page in two segments, non-NULL rows then `score IS NULL` rows ordered by
   `id`, and store the segment in the cursor.

Write `NULLS FIRST` or `NULLS LAST` explicitly so engines agree, and make
the index match it.

## Backward paging

To fetch the page before a cursor in `created_at, id` order:

```sql
SELECT * FROM (
  SELECT ... FROM t
  WHERE (created_at, id) < (:created_at, :id)
  ORDER BY created_at DESC, id DESC
  LIMIT :page_size + 1
) p
ORDER BY created_at, id;
```

The extra row tells you whether an earlier page exists. Return the page in
the normal order with `startCursor` from its first row and `endCursor` from
its last row.

## Cursor payload

```json
{"v": 2, "dir": "next", "k": ["2026-10-07T13:21:19.323512Z", 48213],
 "q": "sha256(filters + sort + page contract)", "asof": "2026-10-07T13:00:00Z",
 "exp": 1791380479}
```

- Keys are the boundary row's exact database values as strings, not values
  that went through a lossy client type. A microsecond timestamp truncated
  to milliseconds lands before the real value: an ascending walk then
  returns the boundary row and its millisecond neighbours again; rounding
  up instead skips rows.
- `q` binds the cursor to the query; reject a cursor whose fingerprint does
  not match the current request.
- Sign with an HMAC (or encrypt) and base64url-encode. Base64 alone is not
  opacity.
- Never put permissions, tenant scope or user identity in the cursor as a
  substitute for checking them.
- A deleted boundary row does not matter for a value cursor: the predicate
  still positions correctly (verified: after deleting the cursor row the
  next page started at the following ID).

## Page envelope

```json
{"items": [...], "next_cursor": "...", "prev_cursor": "...",
 "total_estimate": 12840}
```

`next_cursor` empty or absent means end. Clients loop until it is empty,
not until a short page. Never return a total that costs a full scan per
request; cache, estimate or drop it.

## Offset still acceptable

Small bounded sets where page numbers are a real requirement (an admin
table with a few thousand rows that changes rarely), or one-off reports
over a frozen snapshot. Even there, keep the deterministic order with an ID
tie-breaker.

## Walk-all-pages test

1. Seed rows with many duplicate sort values, NULLs if allowed and edge
   values such as equal timestamps with different IDs.
2. Walk forward with random page sizes from 1 to max, collecting IDs.
3. Between page requests, insert rows before and after the cursor and
   delete the boundary row and random other rows.
4. Assert that every row present from start to end appears exactly once,
   in the order of one unpaginated query, and nothing deleted before it was
   reached appears.
5. Repeat backward, with mixed sort directions, and with the cursor
   decoded and re-encoded through the client language.
