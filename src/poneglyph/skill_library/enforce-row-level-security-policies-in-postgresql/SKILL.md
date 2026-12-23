---
name: enforce-row-level-security-policies-in-postgresql
description: "use this when isolating multi-tenant data inside a shared PostgreSQL database using Row-Level Security (RLS) policies, session tenant context, and non-bypass application roles so a missing WHERE clause cannot leak another tenant's rows. Not for single-tenant databases."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, postgresql, security, multi-tenant, rls, databases"
  example-task: "A SaaS app stores all customers' invoices in one table; add PostgreSQL RLS policies keyed on `app.tenant_id` so every query is automatically scoped."
---
# Enforce Row-Level Security (RLS) in PostgreSQL

## When to use / not
- Use in shared-schema multi-tenant PostgreSQL apps as defense-in-depth against missing `WHERE tenant_id = ...` bugs.
- Not for single-tenant databases or when tenants already live in separate physical databases.

## Steps
1. Ensure the application connects as a **dedicated non-owner, non-superuser role without `BYPASSRLS`** (table owners bypass RLS unless `FORCE ROW LEVEL SECURITY` is enabled).
2. Enable RLS on each tenant table: `ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;` (and `FORCE ROW LEVEL SECURITY` if the app role owns the table).
3. Create explicit policies for reads (`USING`) and writes (`WITH CHECK`) keyed on a transaction-scoped setting: `CREATE POLICY tenant_isolation ON invoices USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid);`.
4. At the start of **every database transaction** (crucial under PgBouncer transaction pooling), derive the tenant ID strictly from **authenticated server-side authorization** and set it transaction-locally via parameterized `SELECT set_config('app.tenant_id', $1, true);` — never trust client-supplied headers directly or use session-level `SET`.
5. Add composite indexes leading with `tenant_id` and write separate integration tests for: (a) **missing/unset** `app.tenant_id` (returns 0 rows, blocks writes), (b) **malformed** UUIDs (rejected cleanly), and (c) **cross-tenant access** (note that setting another valid tenant's UUID selects *that* tenant's rows—so tenant isolation relies on deriving `app.tenant_id` from verified auth and rejecting mismatched `INSERT`/`UPDATE`).

## Pitfalls
- Using session-level `SET` with connection pooling — the next request on that pooled connection inherits the previous tenant's ID.
- Connecting as the table owner or a `BYPASSRLS` role in production — silently skips all RLS policies.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
