---
name: choose-primary-key-types
description: "Use this when designing tables and choosing between bigint identity, UUIDv4, UUIDv7, ULID or natural keys. Covers index locality and write amplification of random UUIDs, exposing IDs in URLs, distributed generation, storage sizes, and database-specific types."
metadata:
  version: "1.0.0"
  tags: "primary-keys, uuid, uuidv7, ulid, bigint, identity, database-design"
  example-task: "Starting a new multi-region service on PostgreSQL; the team wants UUIDv4 primary keys for everything. Pick key types and explain trade-offs."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Choose primary key types

## Decision table

| Situation | Do |
| --- | --- |
| Single database, internal | bigint GENERATED ALWAYS AS IDENTITY |
| IDs generated in clients or many services | UUIDv7 (RFC 9562, time-ordered) stored as native uuid type |
| IDs exposed publicly and enumeration matters | random UUID or separate public id; do not rely on obscurity for authz |
| Natural keys (email, SKU) | unique constraint, not primary key; they change |

## Commands and code

```sql
CREATE TABLE orders (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ...);
-- PG 18: uuidv7() built in; earlier: generate in app (uuid6/uuid-utils libs)
CREATE TABLE events (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), ...);  -- v4, random
-- MySQL: store as BINARY(16); UUID_TO_BIN(uuid, 1) reorders v1 time bits
```

## Pitfalls

- UUIDv4 primary keys scatter inserts across the B-tree, causing page splits, cache misses and more WAL; v7 avoids it.
- UUIDv7 leaks creation time; fine for most, not for privacy-sensitive identifiers.
- Storing UUIDs as varchar(36) more than doubles index size and slows comparisons.
- serial in PostgreSQL has owner and permission quirks; identity columns are the modern form.
