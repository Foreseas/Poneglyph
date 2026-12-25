# Authorization tables

## Which check catches which bug

| Bug | Example | Check that catches it | Where it lives |
|---|---|---|---|
| BFLA (function level) | regular user calls `DELETE /admin/users/7` | role or permission for the operation | route or handler |
| BOLA / IDOR (object level) | `GET /invoices/4712` returns another tenant's invoice | `can(subject, action, object)` or tenant-scoped query | loader, repository, resolver |
| BOPLA write (mass assignment) | `PATCH /me {"role":"admin"}` | per-role writable-field allowlist | input binding |
| BOPLA read (data exposure) | profile JSON includes `password_hash`, `internal_notes` | per-role response view | serializer |
| Nested object | `/invoices/1/comments/99` where 99 belongs to invoice 2 | scope child by parent and tenant | repository |
| Side door | CSV export job lists all tenants | principal carried into the job, re-checked | job runner |
| Enumeration | 403 for foreign IDs, 404 for missing | uniform denial | error handling |

## PostgreSQL 17.11 RLS measurements (October 2026)

Historical measurements. Run production on a patched release: 18.7, 17.12, 16.16, 15.20 and 14.25 (2026-11-12) fixed CVE-2026-120154, where `INSERT ... ON CONFLICT DO UPDATE` could read rows despite row security, and CVE-2026-16237, where the same statement could read and change rows outside the `WHERE` condition of an updatable view. PostgreSQL 19 came out after the fix.

Setup: table `invoices(id, tenant_id, amount, email unique)`, rows id 1
(tenant A) and id 2 (tenant B), policy
`USING (tenant_id = current_setting('app.tenant', true))`, app session set
to tenant A.

| Test | Result |
|---|---|
| owner role, RLS enabled, no FORCE | sees ids 1 and 2 |
| owner role, FORCE ROW LEVEL SECURITY | sees id 1 |
| owner role, FORCE, tenant unset in fresh session | 0 rows (NULL compares false) |
| superuser, FORCE | sees ids 1 and 2 |
| non-owner role, base table | sees id 1 |
| non-owner role, default view owned by table owner (no FORCE) | sees ids 1 and 2 |
| non-owner role, view `WITH (security_invoker = true)` | sees id 1 |
| insert email `b@x` (exists in tenant B), global UNIQUE | `duplicate key ... invoices_email_key`: existence leak |
| insert id 2 for tenant A | `duplicate key ... invoices_pkey`: existence leak |
| update own row `set tenant_id = 'B'` | `new row violates row-level security policy` |
| update foreign row by id | `UPDATE 0`, no error |
| insert row with tenant B | `new row violates row-level security policy` |
| comment with single-column FK to invoice 2 (tenant B) | `INSERT 0 1`: cross-tenant link created |
| comment with FK to missing invoice 999 | FK violation: existence oracle |
| comment with composite FK `(tenant_id, invoice_id)` to invoice 2 | FK violation: blocked |
| app role runs `SET app.tenant = 'B'` | sees id 2 |
| `SET` inside txn, commit, next request without tenant (same connection) | still sees id 1 |
| `SET LOCAL` inside txn, commit, next request without tenant | 0 rows |
| `current_setting('app.tenant', true)` after reset in a session that used it | `''` (not NULL); `''::uuid` errors |
| second permissive policy `FOR SELECT USING (current_setting('app.role', true) = 'support')` | support session sees ids 1 and 2 |
| tenant condition as `AS RESTRICTIVE` plus support policy | support session sees id 1 |
| only a `RESTRICTIVE` policy, no permissive one (PostgreSQL manual, not re-measured) | no rows visible or writable for the role |

## RLS setup template

```sql
alter table invoices enable row level security;
alter table invoices force row level security;
create policy tenant_only on invoices as restrictive to app_user  -- omit TO and it applies to PUBLIC, admin role included
  using (tenant_id = nullif(current_setting('app.tenant', true), '')::uuid)
  with check (tenant_id = nullif(current_setting('app.tenant', true), '')::uuid);
create policy app_access on invoices to app_user using (true) with check (true);
alter table invoices add constraint invoices_tenant_id_uq unique (tenant_id, id);
-- children reference (tenant_id, invoice_id), unique keys include tenant_id
create view invoice_totals with (security_invoker = true) as ...;
-- per transaction in the app:
-- begin; select set_config('app.tenant', $1, true); ...; commit;
```

The permissive policy `app_access` is required: restrictive policies only
narrow it, and without any permissive policy every row is denied. Scope it
per command if the app role must not delete.

App role: not the table owner, not superuser, no `BYPASSRLS`. Cross-tenant
admin work: a separate role and connection, audited, never a session flag.

## Negative test matrix template

| Surface | Action | Actor | Target | Expected |
|---|---|---|---|---|
| `GET /invoices/:id` | read | user A | invoice of B | uniform not-found, no body data |
| `PATCH /invoices/:id` | update | user A | invoice of B | uniform not-found, row unchanged |
| `PATCH /invoices/:id` | update `tenant_id`, `owner_id` | user A | own invoice | field ignored or rejected |
| `GET /invoices?q=` | search | user A | term only in B's data | 0 results, total 0 |
| `POST /exports` | export | user A | all invoices | file contains only A's rows |
| GraphQL `node(id:)` | read | user A | B's global ID | null plus uniform error |
| signed PDF URL | request a URL | user A | B's document id | no URL issued (a minted URL works for whoever holds it until expiry) |
| share or invitation link | open | anyone holding it | link after revoke, expiry or owner change | denied |
| share link for one document | read sibling or write | holder of the link | other document, write action | denied |
| `/admin/*` | any | tenant admin A | admin function | denied |
| any | read | user removed from tenant A | A's objects | denied immediately after revoke |

Seed both tenants with every resource type; a new endpoint without rows in
this matrix fails CI.
