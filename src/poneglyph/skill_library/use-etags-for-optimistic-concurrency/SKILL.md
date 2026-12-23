---
name: use-etags-for-optimistic-concurrency
description: "Use this when two clients can edit the same resource over HTTP and the last write silently wins. Covers ETag generation from a version column, If-Match on PUT/PATCH/DELETE, 412 vs 428 responses, weak vs strong validators, and mapping to a conditional UPDATE in the database."
metadata:
  version: "1.0.0"
  tags: "optimistic-concurrency, etag, if-match, http-412, lost-update, conditional-request, versioning"
  example-task: "Two admins edit the same product in our REST API and overwrite each other's changes. Add optimistic concurrency with ETags."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use etags for optimistic concurrency

## Decision table

| Situation | Do |
| --- | --- |
| GET | return ETag: "<version>" (strong) from a version column or hash of the representation |
| Update or delete | require If-Match; missing header -> 428 Precondition Required |
| Version mismatch | 412 Precondition Failed; client refetches and merges |
| DB write | UPDATE ... SET version = version + 1 WHERE id = ? AND version = ?; 0 rows -> 412 |

## Commands and code

```sql
UPDATE product SET name = :name, version = version + 1
WHERE id = :id AND version = :expected_version
RETURNING version;  -- no row returned => 412
-- HTTP: ETag: "17"   If-Match: "17"
```

## Pitfalls

- Weak ETags (W/) are not allowed for If-Match comparisons in strong mode; use strong ETags for writes.
- Comparing the version in application code before an unconditional UPDATE still races; the condition must be in the UPDATE.
- Proxies and compression may alter ETags (some servers append -gzip); compare on the stored version, not the transformed header.
- CORS: expose ETag via Access-Control-Expose-Headers or browsers cannot read it.
