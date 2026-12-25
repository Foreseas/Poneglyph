# Multi-tenant isolation tables and counterexamples

Companion to `isolate-multi-tenant-data`. Rules follow AWS SaaS guidance for
PostgreSQL (silo/bridge/pool, RLS recommendations, data access patterns),
the PostgreSQL 18 manual (Row Security Policies, CREATE POLICY,
`set_config`/`current_setting`), and PgBouncer pooling-mode docs. "Lab"
marks checks measured on PostgreSQL 17.11 (`lab_pg.py`, 54/54) or in the
pure-Python simulation (`lab_sim.py`, 26/26), October 2026. Both are the
author's own scripts and not part of this library.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Partitioning model, RLS ENABLE/FORCE, roles, policy shape, tenant-context scope, pool leakage, bypass vectors, key covert channels, catalog audit | **this skill** |
| Per-request subject/action/object checks, IDOR/BOLA, field-level authz, uniform 404, ReBAC | `enforce-object-level-authorization` |
| Per-tenant throttles, quotas, noisy-neighbour queues | `design-rate-limits`, `design-bulkheads`, `design-backpressure-and-bounded-queues` |
| Untrusted input reaching SQL text | `prevent-sql-injection` |
| Rolling DB credentials | `rotate-secrets-without-downtime` |
| Adding tenant_id / composite keys to large live tables | `migrate-live-schemas` |

## Silo / bridge / pool trade-offs

| Aspect | Silo (instance/account per tenant) | Bridge (DB or schema per tenant) | Pool (shared tables + tenant_id) |
| --- | --- | --- | --- |
| Enforcement layer | Network, IAM role, credentials | DB grants, per-tenant secret/role | App predicates + RLS |
| Noisy neighbour | None | Moderate | High |
| Blast radius | Minimal | Increased | Large |
| Cost efficiency | Least | Moderate | Most |
| Onboarding | Complex, slow | Complex | Simple, fast |
| Metering / per-tenant monitoring | Simple | Moderate | Complex, needs app instrumentation |
| Connections (per-tenant pools) | `tenants × instances × pool` | same for DB-per-tenant | `instances × pool` |
| Typical failure | Ops drift across stacks | Shared role reads all schemas; `search_path` leak | Missing WHERE, owner connection, session-scope context |

Source matrix: AWS "Choose the right PostgreSQL data access pattern".
PostgreSQL bridge: prefer database-per-tenant over schema-per-tenant
(schemas share on-disk directory; inode limits at scale). Connection example
(lab): 200 tenants × 4 instances × 5 = 4000 vs pool 20.

## RLS policy checklist (per tenant table)

| Item | Required setting | Counterexample (lab) |
| --- | --- | --- |
| Enable | `ALTER TABLE t ENABLE ROW LEVEL SECURITY` | Never enabled: catalog audit flags it |
| Force | `ALTER TABLE t FORCE ROW LEVEL SECURITY` | ENABLE only: owner saw 3/3 rows |
| App role | Not owner, `NOBYPASSRLS`, not superuser | BYPASSRLS / superuser saw 3/3 even with FORCE |
| Policy exists | At least one permissive policy | Zero policies: default deny, 0 rows |
| Predicate | `tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid` | "unset ⇒ all rows" returned 2/2 tenants |
| USING | Tenant predicate | — |
| WITH CHECK | Same tenant predicate on every write policy | `WITH CHECK (true)`: planted row in B; moved row to B |
| Combination | Tenant predicate `AS RESTRICTIVE` when other permissive policies exist | Support permissive policy opened 2/2 |
| Keys | `UNIQUE (tenant_id, …)`, composite FK `(tenant_id, parent_id)` | Global UNIQUE / PK / single-column FK leaked existence and linked across tenants |
| Privileges | No `TRUNCATE` for app role | TRUNCATE as tenant A emptied tenant B |
| Index | Lead with `tenant_id` | Policy predicate used `Index Only Scan` on `(tenant_id)` (200k rows → 4000) |

## `set_config` / `SET` scope

| Form | Scope | Pooled connection reuse | PgBouncer transaction mode |
| --- | --- | --- | --- |
| `SET app.tenant_id = …` / `set_config(…, false)` | Session | Leaks to next tx that forgets (lab) | `SET/RESET`: Never; `server_reset_query` not run |
| `SET LOCAL …` / `set_config(…, true)` | Current transaction | Reset at commit → next tx 0 rows (lab) | Safe if set inside the same tx |
| `set_config(…, true)` in autocommit | That one statement | Next statement sees `''` → 0 rows (lab) | Same |
| Session pooling + `DISCARD ALL` reset | Session cleared on release | Safe on rebind (sim) | n/a |

`current_setting(name)` raises if never defined; `current_setting(name, true)`
returns NULL in a fresh session and `''` after a set/reset in that session
(lab) — hence `nullif(…, '')`.

Simulation (12 clients, 3 servers, 3000 tx, transaction pooling): session
scope with 5% forgotten sets → 99 cross-tenant reads; 20% → 398; local
scope → 0.

## Bypass vectors

| Vector | Why it bypasses | Mitigation |
| --- | --- | --- |
| Table owner | Owners skip RLS unless FORCE | FORCE + app never owner |
| `BYPASSRLS` / superuser | Always skip, FORCE irrelevant | Audit `pg_roles.rolbypassrls`; app role without it |
| Default view | Runs with view owner's rights | `WITH (security_invoker = true)` (PG 15+) or FORCE |
| `SECURITY DEFINER` function | Runs as function owner | Owner = non-bypass role, FORCE on tables, fixed `search_path`; owned by superuser leaked 3/3 even with FORCE (lab) |
| Unique / PK / FK checks | Integrity checks ignore RLS | Tenant-scoped composite keys; surrogate ids |
| Single-column FK to tenant table | Reference to foreign tenant row accepted | Composite FK `(tenant_id, id)` |
| `TRUNCATE` | Not subject to RLS | Never grant to app role |
| Session tenant setting | Survives across pooled requests | `set_config(…, true)` per tx |
| Any SQL on the connection | Can re-set `app.tenant_id` | Keep app predicates; prevent injection; no client raw SQL |
| `search_path` (bridge) | Session path survives; shared role has USAGE on all schemas | `SET LOCAL search_path`; per-tenant role/credential |
| Thread-local context | Reused worker thread keeps last tenant | `contextvars`; reset in `finally`; tenant in job payload |

## Catalog audit queries (run in CI)

| Finding | Query sketch |
| --- | --- |
| Tenant table without RLS or FORCE | `pg_class` ⨝ `pg_attribute(attname='tenant_id')` where `NOT relrowsecurity OR NOT relforcerowsecurity` |
| RLS table with zero policies | `relrowsecurity AND NOT EXISTS (pg_policy WHERE polrelid = oid)` |
| Non-superuser bypass roles | `pg_roles WHERE rolbypassrls AND NOT rolsuper` |
| Views without invoker rights | `pg_class relkind='v'` where `reloptions` lacks `security_invoker=true` |
| Definer functions owned by bypass roles | `pg_proc WHERE prosecdef` ⨝ `pg_roles` on `proowner` with `rolsuper OR rolbypassrls` |

## Isolation test matrix (two tenants A, B)

| Path | As A against B | Expected |
| --- | --- | --- |
| Direct SELECT by id | `SELECT … WHERE id = b_id` | 0 rows |
| UPDATE / DELETE by id | foreign id | 0 rows affected |
| INSERT with `tenant_id = B` | — | policy violation |
| UPDATE moving row to B | `SET tenant_id = B` | policy violation |
| Upsert `ON CONFLICT` | conflicting foreign row | error, not silent update |
| View / function | owner-rights object | only A rows |
| FK insert | reference B parent id | FK violation (composite) |
| Unique insert | B's natural key | succeeds (tenant-scoped unique) |
| Pooled reuse | next tx without set | 0 rows |
| Missing context | fresh session | 0 rows, no error |
| Job worker | job without tenant | rejected / 0 rows |
| Dump / export | `row_security = off` as filtered role | error, never partial |
| Catalog audit | new table without FORCE | CI fails |
