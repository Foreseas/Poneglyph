---
name: isolate-multi-tenant-data
description: "Choose and enforce how SaaS tenants' data is partitioned and isolated in the database: silo (instance or account per tenant), bridge (database or schema per tenant) or pool (shared tables with tenant_id); in pool, make PostgreSQL row-level security the central guard: ENABLE plus FORCE ROW LEVEL SECURITY, a non-owner app role without BYPASSRLS, tenant context set per transaction with set_config(..., true) or SET LOCAL so pooled connections and PgBouncer transaction mode cannot leak it, fail-closed nullif(current_setting(..., true), '') predicates, USING plus WITH CHECK on every write path, security_invoker views, SECURITY DEFINER and TRUNCATE bypasses, tenant-scoped composite keys, catalog audits for unprotected tables, and app WHERE clauses kept as defense in depth. Per-request object checks stay in enforce-object-level-authorization. Labs: PostgreSQL 17 54/54, simulation 26/26."
metadata:
  version: "1.0.1"
  tags: "multi-tenant, row-level-security, multi-tenancy, tenant-isolation, tenant-data-isolation, data-isolation, saas, saas-tenancy, saas-isolation, tenant-partitioning, partitioning-model, silo-model, bridge-model, pool-model, silo-bridge-pool, database-per-tenant, schema-per-tenant, shared-schema, shared-database, pooled-tenancy, tenant_id, tenant-id-column, postgres, postgresql, postgres-rls, rls, enable-row-level-security, force-row-level-security, create-policy, using, with-check, permissive, restrictive-policy, bypassrls, table-owner-bypass, security-definer, security-invoker, set_config, set-local, current_setting, missing_ok, app.current_tenant, tenant-context, tenant-context-propagation, session-variable, transaction-local, connection-pool, connection-pool-leak, pgbouncer, transaction-pooling, server_reset_query, discard-all, search_path, contextvars, thread-local, row_security, pg_dump, truncate-bypass, covert-channel, composite-foreign-key, tenant-scoped-unique, relrowsecurity, relforcerowsecurity, catalog-audit, cross-tenant-leak, noisy-neighbor, tiered-tenancy, defense-in-depth, supabase, aurora, rds"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our B2B SaaS keeps all tenants in one Aurora PostgreSQL schema with tenant_id columns; queries rely on developers adding WHERE tenant_id, the app connects as the migration owner through PgBouncer in transaction mode and sets the tenant with SET app.current_tenant at checkout, and two enterprise customers demand stronger isolation. Decide silo, bridge or pool per tier, then design the RLS rollout (ENABLE + FORCE, non-owner role, set_config local, WITH CHECK, views, SECURITY DEFINER, composite keys), the CI catalog audit and the two-tenant test matrix."
  resources: "references/multi-tenant-isolation-tables.md"
---

# Isolate multi-tenant data

Use when a SaaS system stores data for several customers and you must decide
**where tenant boundaries live** (separate instances, databases, schemas or
shared tables) and **how the database itself enforces them**, or when a
shared-table design depends on every developer remembering
`WHERE tenant_id = ?`. Inputs are tenant count and growth, tiers and
compliance demands, the database engine and roles, the connection pooler and
its mode, how the tenant reaches the data layer (token, request context,
background job), and every path that reads tenant tables (app, views,
functions, reports, ETL, backups). Produce: a **partitioning model per tier**
(silo / bridge / pool, possibly mixed), a **role and policy design** that
makes the database refuse cross-tenant reads and writes, a **tenant-context
contract** that survives connection pooling, an **audit** that finds
unprotected tables, and a **two-tenant test matrix**.

**Cross-skill ownership.** Deciding whether *this caller* may act on *this
object* (BOLA/IDOR, function- and property-level checks, scoped lookups,
uniform 404s, ReBAC) is `enforce-object-level-authorization`; that skill
treats RLS as a second layer in summary. **This skill owns the tenancy
architecture and the database-enforced isolation engineering**: partitioning
model choice, RLS ENABLE/FORCE and role separation, policy shape (USING vs
WITH CHECK, permissive vs restrictive), tenant-context scoping across pools
and workers, bypass vectors, covert channels through keys, and catalog
audits. Per-tenant throttling and queue fairness against noisy neighbours are
`design-rate-limits`, `design-bulkheads` and
`design-backpressure-and-bounded-queues`. Injection that lets an attacker run
arbitrary SQL (and therefore rewrite the tenant setting) is
`prevent-sql-injection`. Rotating the per-tenant or app DB credentials is
`rotate-secrets-without-downtime`.

## Knowledge that changes decisions

- **Partitioning is a spectrum with different enforcement layers.** AWS
  SaaS guidance names three models: **silo** (own instance, account or VPC
  per tenant; isolation from network, IAM and credentials), **bridge**
  (shared instance, database or schema per tenant; isolation from DB grants
  and per-tenant secrets), and **pool** (shared tables with a tenant key;
  isolation from application code plus RLS). Moving toward pool trades
  isolation strength and blast radius for cost, onboarding speed and
  simpler operations, while metering and per-tenant monitoring get harder
  and noisy-neighbour impact rises (AWS data-access-pattern matrix). Mixed
  tiers are normal: premium tenants in silo, the long tail in pool. For
  bridge on PostgreSQL, AWS recommends database-per-tenant over
  schema-per-tenant: schemas do not separate data on disk and many tenants
  can hit filesystem limits such as inode exhaustion.

- **Bridge and silo multiply connections; pool does not.** One pool per
  tenant database per app instance grows as
  `tenants × instances × pool_size`: 200 tenants × 4 instances × 5 = 4000
  server connections versus 20 for a pooled schema (lab arithmetic). That,
  not storage, usually forces a pooler, a router that pins tenants to
  instances, or a move to pool for small tenants.

- **In a pool, RLS turns "every query must remember WHERE" into one
  central rule** — an automatic `WHERE` the engine adds before user
  predicates (AWS RLS blog; PostgreSQL 5.9). But it binds only roles it
  applies to: **superusers and `BYPASSRLS` roles always bypass**, and the
  **table owner bypasses unless the table has `FORCE ROW LEVEL SECURITY`**.
  Measured on PG 17.11: with `ENABLE` only, the owner saw 3/3 invoices and
  the app role 1/3; after `FORCE`, the owner saw 1/3 while `BYPASSRLS` and
  superuser still saw 3/3 (lab). An app that connects as the migration owner
  has no isolation at all. `ENABLE` with no policy is default deny (0 rows).

- **Use one shared app role with a runtime tenant setting, not a role per
  tenant.** Matching `tenant_id` to `current_user` needs a PostgreSQL role
  per tenant and scales poorly; the recommended form compares the column to
  `current_setting('app.current_tenant')` set by the application per
  request (AWS Prescriptive Guidance RLS). The setting is only as trustworthy
  as the code that can issue SQL on that connection: any statement can
  re-`SET` it, so RLS defends against forgotten predicates and bugs, not
  against SQL injection or clients with raw SQL (AWS access-pattern blog
  calls this isolation "weak" alone and pairs it with mandatory app
  predicates and review).

- **Scope the tenant setting to the transaction, never the session.**
  `set_config(name, value, is_local)` with `is_local = true` (`SET LOCAL`)
  lasts until the transaction ends; `false` (`SET`) lasts for the session
  (PostgreSQL 9.28). On one reused connection, a session-scope set for
  tenant A was still visible in the next transaction that forgot to set a
  tenant (leak), while a local set reset at commit and the next transaction
  saw 0 rows (lab). In autocommit, a local set dies with its own statement,
  so set the tenant inside the same explicit transaction as the queries.
  PgBouncer transaction pooling marks `SET/RESET` as **never** compatible,
  and `server_reset_query` (default `DISCARD ALL`) is **not run** in
  transaction mode; simulated with 12 clients on 3 server connections and
  5% of requests forgetting the set, session-scope settings produced 99
  cross-tenant reads per 3000 transactions (398 at 20%), local settings 0
  (lab).

- **Make the predicate fail closed.** `current_setting(name)` without
  `missing_ok` raises when the setting was never defined; with
  `missing_ok = true` it returns NULL in a fresh session but `''` after the
  setting was once set and reset (lab). Write
  `tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid` so
  a missing tenant yields zero rows instead of a cast error. Never write
  "no tenant means all rows" (`setting IS NULL OR ...`): with context
  missing it returned every tenant (lab). Admin and cross-tenant jobs get a
  separate audited role, not an empty setting.

- **USING filters existing rows; WITH CHECK guards new rows — split
  policies reopen writes.** A `FOR ALL` policy with only `USING` reuses it as
  `WITH CHECK`: inserting a foreign-tenant row and moving an own row to
  another tenant both failed, and updating a foreign row by id silently
  affected 0 rows (PG CREATE POLICY; lab). Separate `FOR SELECT` plus
  `FOR INSERT ... WITH CHECK (true)` let tenant A plant a row in tenant B; an
  `UPDATE` policy with `WITH CHECK (true)` let A move its row out to B when
  the statement read no columns, while `UPDATE ... WHERE id = 2` was still
  rejected because rows the statement reads must also pass the SELECT policy
  (PG Table 300 note [a]; lab). Every write policy needs an explicit tenant
  `WITH CHECK`.

- **Permissive policies OR; restrictive policies AND.** Adding a "support
  may read" permissive policy opened all tenants (2/2 rows); making the
  tenant predicate `AS RESTRICTIVE` kept support inside the tenant (1/2). A
  table with only restrictive policies denies everything (PG CREATE POLICY;
  lab).

- **Objects that run with someone else's rights bypass the caller's
  policy.** A default view executes with its **owner's** rights: owned by the
  table owner without `FORCE`, it returned 3/3 rows to the app role;
  `WITH (security_invoker = true)` returned 1/3 (PG 15+). A `SECURITY
  DEFINER` function owned by the table owner leaked 3/3 until `FORCE` was set
  (then 1/3, filtered by the caller's session setting); one owned by a
  superuser or `BYPASSRLS` role leaked 3/3 even with `FORCE` (lab). Own
  definer functions by a non-bypass role, pin `search_path`, and prefer
  invoker rights.

- **Integrity checks and TRUNCATE ignore RLS.** Unique, primary-key and
  foreign-key checks bypass row security by design (PG 5.9 "covert
  channel"). A global `UNIQUE(email)` told tenant A that tenant B has
  `b@x`; a global PK leaked that id 3 exists; a single-column FK let A attach
  a comment to B's invoice. `UNIQUE (tenant_id, email)` and composite FKs
  `(tenant_id, invoice_id)` closed both (lab). `TRUNCATE` is not subject to
  RLS: an app role granted TRUNCATE wiped tenant B while scoped to A (lab) —
  never grant it to the app role.

- **Backups and exports must not silently filter.** `row_security = off`
  does not bypass RLS; it raises an error when a query would be filtered, so
  a dump or ETL run fails loudly instead of omitting tenants (PG 5.9; lab).

- **Indexes still work under the policy.** `current_setting` is STABLE, so
  `tenant_id = nullif(current_setting(...), '')::uuid` became an Index (Only)
  Scan condition on `(tenant_id)` over 200k rows, returning exactly tenant
  A's 4000 rows (lab EXPLAIN). Lead composite indexes and unique keys with
  `tenant_id`; keep policy expressions on the row's own columns (sub-selects
  in policies cost per query and can race under READ COMMITTED, PG 5.9).

- **Schema-per-tenant via `search_path` leaks the same way.** A session
  `SET search_path = t_b` survived into the next transaction on the reused
  connection; `SET LOCAL search_path` reset at commit and the unqualified
  table stopped resolving (fail closed). Schema `USAGE` granted to one shared
  app role lets it read every tenant's schema when qualified (lab) — bridge
  isolation needs per-tenant roles or credentials, not just a path.

- **Tenant context must travel explicitly through the app.** A
  `threading.local` tenant not reset in `finally` leaked to the next task on
  a reused worker thread; `contextvars` kept per-task values in asyncio and
  an unset task saw `None`; jobs must carry `tenant_id` in the payload
  rather than inherit ambient state (lab).

## Method

1. Classify tenants by tier, compliance, size and noisy-neighbour risk.
   Assign silo, bridge (prefer database-per-tenant on PostgreSQL) or pool per
   tier; record the enforcement layer each relies on (network/IAM, grants
   plus per-tenant credentials, or app predicates plus RLS) and the
   connection math.
2. For pool tables: add `tenant_id NOT NULL`, lead PKs, uniques, FKs and
   indexes with it (composite keys), and derive it on the server, never from
   a client field.
3. Create roles: migration **owner** (DDL only), **app** role (not owner, no
   `BYPASSRLS`, no `TRUNCATE`), and a separate audited **cross-tenant** role
   for admin/ETL. The app never connects as owner.
4. On every tenant table: `ENABLE` and `FORCE ROW LEVEL SECURITY`; one
   tenant policy `FOR ALL USING (pred) WITH CHECK (pred)` with the
   fail-closed `nullif(current_setting('app.tenant_id', true), '')::uuid`
   predicate, declared `AS RESTRICTIVE` when other permissive policies
   exist. Views `security_invoker = true`; definer functions owned by a
   non-bypass role with fixed `search_path`.
5. Tenant context contract: at the start of each unit of work, open a
   transaction and call `set_config('app.tenant_id', $tenant, true)` (bound
   parameter) before any query; never session `SET`; in PgBouncer
   transaction mode this is the only safe form. Carry tenant in request
   context (`contextvars` or framework scope) and in every job payload.
6. Keep app `WHERE tenant_id = ?` (or ORM scope) as defense in depth: a leak
   then needs both a missing predicate and a wrong context.
7. Audit in CI and on deploy: tables with a `tenant_id` column where
   `relrowsecurity` or `relforcerowsecurity` is false; RLS tables with zero
   policies; non-superuser roles with `rolbypassrls`; definer functions
   owned by bypass roles; views without `security_invoker`; grants of
   TRUNCATE to the app role. Fail the build on any finding.
8. Run dumps and tenant exports with `row_security = off` under the
   cross-tenant role so silent filtering errors out.
9. Prove with a two-tenant matrix per table and path (direct, view,
   function, FK insert, unique insert, upsert, update-move, pooled reuse
   without context, job worker). The bundled labs cover these mechanisms
   (PostgreSQL 17 lab 54 checks, simulation 26).

## Failure modes

- **App connects as table owner** without `FORCE` — RLS is decoration.
- **`BYPASSRLS` or superuser app role** — `FORCE` cannot help.
- **Session-scope tenant `SET`** behind a pool or PgBouncer transaction mode
  — the next request inherits the previous tenant.
- **Fail-open predicate** — "no tenant set ⇒ all rows", or a cast error
  the app catches and retries without context.
- **Write policy without tenant `WITH CHECK`** — rows planted in or moved
  to another tenant.
- **Extra permissive policy** for support/admin silently OR-ed with tenant
  isolation.
- **Owner-rights view or definer function** returning every tenant.
- **Global unique / single-column FK** — existence oracle and cross-tenant
  references.
- **TRUNCATE granted** to app role — wipes all tenants.
- **New table shipped without RLS** — no catalog audit in CI.
- **Bridge via `search_path`** with one shared role — schemas are
  namespaces, not walls.
- **Thread-local tenant not reset**; jobs that inherit ambient tenant.
- **Relying on RLS alone** while SQL injection or raw client SQL can reset
  the setting.

## Application rules

- Prefer **isolate-multi-tenant-data** when the question is *how tenants
  are partitioned or how the database enforces tenant boundaries* (RLS,
  roles, tenant context, pool leakage, keys, audits).
- Prefer **enforce-object-level-authorization** when it is *whether this
  caller may access this object* in API, resolver, export or job code.
- Prefer **design-rate-limits** / **design-bulkheads** for per-tenant
  capacity and noisy-neighbour throttling.
- Prefer **prevent-sql-injection** when untrusted input reaches SQL text.
- Prefer **migrate-live-schemas** for rolling `tenant_id` columns and
  composite keys onto large live tables.

## Aliases and related tags

Multi-tenancy, tenant isolation, SaaS data partitioning, shared schema,
pooled tenancy, database per tenant, schema per tenant, Postgres RLS,
row-level security, FORCE ROW LEVEL SECURITY, BYPASSRLS, set_config,
SET LOCAL, app.current_tenant, PgBouncer transaction pooling,
security_invoker, SECURITY DEFINER, cross-tenant leak, Supabase RLS.

## References

Partitioning trade-offs, RLS policy checklist, setting scope, bypass
vectors and the isolation test matrix:
`references/multi-tenant-isolation-tables.md`.

## Sources

- AWS Database Blog — Multi-tenant data isolation with PostgreSQL Row Level
  Security (silo/bridge/pool, owner bypass, FORCE, BYPASSRLS,
  `current_setting('app.current_tenant')`, pooler caveat) —
  https://aws.amazon.com/blogs/database/multi-tenant-data-isolation-with-postgresql-row-level-security/
- AWS Prescriptive Guidance — Row-level security recommendations —
  https://docs.aws.amazon.com/prescriptive-guidance/latest/saas-multitenant-managed-postgresql/rls.html
- AWS Prescriptive Guidance — PostgreSQL pool model —
  https://docs.aws.amazon.com/prescriptive-guidance/latest/saas-multitenant-managed-postgresql/pool.html
- AWS Database Blog — Choose the right PostgreSQL data access pattern for
  your SaaS application (isolation matrix, database vs schema per tenant,
  RLS weak alone) —
  https://aws.amazon.com/blogs/database/choose-the-right-postgresql-data-access-pattern-for-your-saas-application/
- PostgreSQL 18 docs — 5.9 Row Security Policies —
  https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- PostgreSQL 18 docs — CREATE POLICY (USING vs WITH CHECK, Table 300,
  permissive/restrictive, views and security_invoker) —
  https://www.postgresql.org/docs/current/sql-createpolicy.html
- PostgreSQL 18 docs — 9.28 `set_config` / `current_setting` —
  https://www.postgresql.org/docs/current/functions-admin.html
- PgBouncer — Features (SQL feature map per pooling mode) —
  https://www.pgbouncer.org/features.html
- PgBouncer — Configuration (`server_reset_query` not used in transaction
  pooling) — https://www.pgbouncer.org/config.html
- Local labs, October 2026: PostgreSQL 17.11 (54/54) and Python simulation
  (26/26).
