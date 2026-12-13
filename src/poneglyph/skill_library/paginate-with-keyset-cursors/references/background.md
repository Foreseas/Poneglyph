# Paginate with keyset cursors: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when building or fixing anything that returns a collection in pieces: a
REST, RPC or GraphQL list endpoint, infinite scroll or "load more", an admin
table, an export or sync client that must read every row, or a batch job,
backfill or migration that walks a large table in chunks. Also use when users
report duplicates or missing items between pages, when deep pages get slower,
or when reviewing a list endpoint before it ships. Inputs are the query
(filters, sort order the product needs), the schema and indexes, how fast the
data changes and which columns change, who consumes the pages (UI, partners,
SDKs with auto-pagination, jobs) and whether they need page numbers, totals or
backward navigation. Produce the sort key, the seek predicate and index, the
cursor format and validation rules, the page-size contract, and tests that
walk every page under concurrent writes.

## Knowledge that changes decisions

Offset carries no context. SQL defines OFFSET as sorting the rows and then
dropping the first N, so the database still reads, sorts and discards every
skipped row, and cost grows with page depth (Markus Winand, Use The Index,
Luke). The same holds for `LIMIT n, m`, `ROW_NUMBER()` filters and ORM page
numbers. Worse, the numbering is recomputed per request: rows inserted before
the current position shift later pages and show items twice, deletions shift
them the other way and silently skip items (Slack's channel-history example).
The seek or keyset method instead filters for rows that sort after the last
row already returned, so an index on the sort key jumps straight to the
position and concurrent inserts elsewhere do not move the window.

Keyset is only correct on a deterministic, total order. If the sort key has
ties, "after the last value" either skips the remaining tied rows (strict
comparison) or repeats them (inclusive comparison), and without a unique
order the database may even return ties in a different order per execution,
for example under parallel query. Always append a unique column, normally the
primary key, as the last sort key and include it in the predicate and the
index. Winand's rule: paging requires a deterministic sort order.

Multi-column positions compare lexicographically. The SQL row value
`(a, b) > (x, y)` means exactly "sorts after" when every column has the same
direction, and PostgreSQL and Db2 can use it as an index access predicate.
Support varies: SQL Server has no row values, Oracle rejects range operators
on them, and MySQL evaluates them correctly but, per Winand, may not use them
for index access, so check the plan and fall back to the expanded form
`a >= x AND NOT (a = x AND b <= y)` or `a > x OR (a = x AND b > y)` with a
redundant leading `a >= x` so the optimizer gets an access predicate. A row
value cannot express mixed directions (`a DESC, b ASC`); expand it per
column, and give it an index whose column directions match or are the exact
reverse.

NULLs break the comparison. In PostgreSQL a row comparison that reaches a
NULL pair is unknown, so a cursor whose sort value is NULL, or rows whose sort
value is NULL, silently drop out and paging can stop early. Engines also
disagree on where NULLs sort: PostgreSQL puts them last for ASC and first for
DESC, SQLite and MySQL treat them as smallest. Make sort columns NOT NULL,
sort on a COALESCE expression with a matching expression index, or page the
non-NULL and NULL segments separately and record the segment in the cursor.

The cursor must reproduce the position exactly. Encode the last row's sort
values, not its offset and not just its ID: an ID-only cursor needs a lookup
of that row, and if the row was deleted the position is lost. Relay's
reference algorithm simply ignores an `after` cursor whose edge no longer
exists, which restarts paging from the start. Encode values losslessly:
PostgreSQL timestamps carry microseconds while JavaScript Date keeps
milliseconds, so a cursor that round-trips through Date lands slightly before
the real value and returns rows again, or after it and skips rows; floats and
decimals have the same trap. Text keys must be compared by the database under
the query's collation, never re-sorted or compared in application code.

The cursor is a contract surface. Google AIP-158 requires page tokens to be
opaque so clients cannot depend on their contents, notes that base64 alone is
not obfuscation, and forbids tokens from carrying authorization: every page
request is authorized again. Bind the token to the query that produced it,
because AIP-158 expects other request parameters to stay the same and an
error otherwise; include a version so the encoding can change, and sign or
encrypt it when a forged position could expose rows or bypass limits.
Slack's opaque cursor shows the payoff: one cursor parameter carries keyset
values for one endpoint, an encoded offset for a legacy endpoint and several
per-shard positions for a fan-out query. Stored tokens may expire; AIP-158
suggests about three days as a rule of thumb.

The page-size contract follows AIP-158: page size optional with a documented
default when absent or zero, values above the maximum coerced down, negative
values rejected, the service may return fewer items (even zero) before the
end, and an empty next token is the only end-of-collection signal. Fetch
limit plus one row to know whether a next page exists without counting.
Adding pagination to an unpaginated list later is a breaking change because
old clients silently get only the first page, so paginate every list from
the start.

What keyset gives up: no jumping to page N and no cheap exact total, since
`COUNT(*)` scans the same rows offset did. Offer filters, search or "jump to
date" seeks instead of page numbers, return an estimated or optional total,
and keep offset only for small, bounded collections where page numbers are a
real requirement. Backward paging reverses every comparison and the ORDER BY,
then reverses the fetched rows so the page is shown in the normal order;
Relay requires the same edge order for `last`/`before` as for
`first`/`after`, and lets `hasPreviousPage` be false during forward paging
when it cannot be computed cheaply.

Keyset is stable against inserts and deletes elsewhere, not against rows
whose sort key changes. Sorting by `updated_at`, score or rank while those
values change moves rows across the cursor, so they are skipped or repeated.
Page on an immutable key, freeze the set with an as-of bound (for example
`created_at <= snapshot_time` recorded in the cursor) or a database snapshot
for exports, or document the behaviour and let clients de-duplicate by ID.
A newest-first feed never shows rows inserted above its first page; fetch
those with a separate "newer than the first cursor" query. Do not use a list
cursor over sequence IDs or timestamps as a durable change-feed position:
values are assigned before commit, so rows can become visible behind a
reader that already moved on.

## Method

1. Write down the product order and make it total by appending the primary
   key (or another unique, immutable column). Mark which sort columns are
   nullable or mutable and decide per column how to handle them.
2. Build the seek predicate for forward and backward paging using
   [the recipes](keyset-recipes.md): row value when all
   directions match and the engine indexes it, expanded form otherwise, with
   NULL handling and a redundant leading bound.
3. Create or verify an index whose columns and directions match the ORDER BY
   (or its exact reverse) after the equality filters, and check the plan for
   an index access predicate on the seek condition, not a sort or filter.
4. Define the cursor: version, direction, exact sort values of the boundary
   row, a fingerprint of filters and sort, optional snapshot bound and
   expiry; serialize, sign or encrypt, base64url. Reject tampered, expired or
   mismatched cursors with a clear client error, and authorize every request.
5. Define the page contract: default and maximum page size, coercion and
   errors, limit plus one for has-more, empty next cursor at the end, and
   whether totals are omitted, estimated or exact for small sets.
6. For exports, sync and backfills, walk the key in batches with each batch
   in its own short transaction, checkpoint the last cursor so a crashed job
   resumes, and route change feeds to commit-order-safe mechanisms.
7. Test by walking every page with random page sizes against a dataset full
   of ties and NULLs, in both directions, while concurrently inserting and
   deleting rows; assert that every row present throughout appears exactly
   once and in order, and compare with one unpaginated query. Add a test
   that deletes the boundary row between requests and one that round-trips
   the cursor through the client's language.
8. When migrating from offset, ship the cursor alongside page numbers, move
   clients and SDK auto-pagination, then retire offset through the API
   evolution process.

## Boundaries and failure modes

Common failures are keyset on a non-unique column such as `created_at`
alone; a row value with mixed sort directions; NULL sort values that end
paging early; cursors holding only an ID that break when the row is deleted;
timestamps or floats losing precision in the cursor; comparing or sorting
text keys in application code; an index whose directions do not match so the
database sorts on every page; transparent cursors that clients start
building themselves; cursors reused with different filters; treating a
cursor as permission to see rows; `COUNT(*)` on every page; returning an
empty page with a next cursor and clients stopping early, or clients that
stop when a page is shorter than requested; sorting by mutable fields
without a snapshot or a documented contract; one long transaction or
server-side database cursor held open for an hour-long export; and adding
pagination with a small default to a list that old clients read in full.

Classifying a pagination change for existing clients and retiring offset
belong to the API evolution skill. Reliable change feeds and commit-order
gaps belong to the transactional-outbox skill. Large backfills under live
traffic belong to the live-schema-migration skill. Generating the walk-all-
pages test inputs belongs to the property-based-testing skill and general
query tuning to the performance-profiling skill. Full-text search ranking
and faceting are out of scope.

Completion means the order is total and indexed with a verified plan; the
seek predicate handles ties, NULLs, mixed directions and both paging
directions; cursors are opaque, versioned, bound to the query, lossless,
validated and never used for authorization; the page-size and end-of-list
contract is documented; mutable keys and newest-first feeds have an explicit
rule; batch jobs checkpoint and use short transactions; and walk-all-pages
tests under concurrent writes pass.
