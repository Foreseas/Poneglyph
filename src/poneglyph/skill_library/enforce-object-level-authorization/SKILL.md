---
name: enforce-object-level-authorization
description: "Stop one user or tenant from reading, changing or deleting another's records (IDOR, BOLA, cross-tenant leaks, mass assignment, missing admin checks) by deciding every access as subject, action and object where the object is loaded, scoping reads and writes by the caller's tenant and owner, enforcing a policy on every route with deny by default, filtering fields per role, covering side doors (list, search, export, batch, GraphQL, jobs, signed URLs, caches), using PostgreSQL row-level security only as a second layer with a permissive policy plus restrictive tenant policy, FORCE, SET LOCAL and security_invoker views, and proving it with a two-tenant negative test matrix and a route coverage gate."
metadata:
  version: "1.1.3"
  tags: "authorization, authz, access-control, broken-access-control, object-level-authorization, bola, broken-object-level-authorization, idor, insecure-direct-object-reference, cwe-639, cwe-862, cwe-863, cwe-284, horizontal-privilege-escalation, vertical-privilege-escalation, privilege-escalation, bfla, broken-function-level-authorization, bopla, broken-object-property-level-authorization, mass-assignment, over-posting, excessive-data-exposure, field-level-authorization, owasp-api1, owasp-api3, owasp-api5, owasp-a01, owasp-top-10, tenant-isolation, multi-tenant, multi-tenancy, cross-tenant, cross-tenant-leak, tenant-scoping, tenant-id, saas-tenancy, data-isolation, ownership-check, permission-check, deny-by-default, least-privilege, policy-enforcement-point, policy-decision-point, rbac, abac, rebac, relationship-based-access-control, zanzibar, openfga, spicedb, cedar, opa, casbin, acl, access-control-list, new-enemy-problem, zookie, permission-revocation, stale-permissions, row-level-security, rls, postgres-rls, create-policy, force-row-level-security, bypassrls, security-invoker, security-definer, covert-channel, supabase-rls, app-tenant-setting, set-local, connection-pool-leak, uuid-ids, guessable-ids, sequential-ids, enumeration, 404-vs-403, graphql-authorization, resolver-authorization, presigned-url, signed-url-scope, export-leak, search-index-leak, admin-endpoint, support-impersonation, authorization-tests, negative-tests, two-account-test, permission-matrix, capability-url, share-link, bearer-capability, invitation-link, object-state-authorization"
  requires: "code-reading, test-execution"
  example-task: "Our multi-tenant invoicing API (Express, Prisma, Postgres) loads invoices by ID alone with Prisma findUnique after checking that the caller is logged in. A customer reported they could open another company's invoice PDF by changing the number in the URL. Support staff use a separate admin route, the CSV export runs as a background job, and the team wants to add Postgres row-level security as a safety net. Design the authorization model, the fix, the RLS setup and the tests that prove no tenant can reach another tenant's data."
  resources: "references/authorization-tables.md, references/background.md"
  basis: "PostgreSQL manual CREATE POLICY and Row Security Policies pages, read 2026-12-12; earlier local measurements on PostgreSQL 17.11 in the tables file; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  status: "verified"
  verified-by: "compared OWASP API1, API3 and API5 (2023), the OWASP Authorization Cheat Sheet, the Zanzibar paper, the MySQL affected-rows rule, the PostgreSQL 19 pages on row security, CREATE POLICY and CREATE VIEW, and the November 2026 PostgreSQL security fixes"
  sources-checked: "2026-12-25"
  not-checked: "the row security measurements on PostgreSQL 17.11 were compared with the manual, not run again; views on versions before 15 have no security_invoker"
---
# Enforce object-level authorization

Use when code reads or changes a record identified by anything the caller can send (path or query ID, body field, header, GraphQL argument, file name, signed link), when a product becomes multi-tenant, when adding roles, admin or support tooling or sharing, when a report names IDOR/BOLA, or when someone proposes row-level security, UUIDs or a gateway as the fix. Inputs: resource types and who may do what, how identity and tenant reach the server, every path that loads or returns the resources (API, export, search, job, cache, storage URL), the ORM or query layer, database roles. Output: access model, enforcement points, database safety net, negative test matrix.

## Decision rules

- Three checks, each fails alone: function level (may this role call the operation: route policy), object level (this caller on this record: loader), property level (which fields may be read or set). Login plus `findUnique({ where: { id } })` is the classic bug.
- Decide as `can(subject, action, object)` where the object is loaded. Route middleware knows the path and role, not who owns record 4711; jobs and resolvers never pass it.
- Scoped lookup beats load-then-check: query by `(tenant_id, id)` or through the owner, so a foreign ID returns no row.
- Scope writes the same way: `UPDATE ... WHERE tenant_id = :ctx AND id = :id` and `DELETE` likewise, treat 0 affected rows as not found (MySQL reports changed rows by default, so confirm the driver counts matched rows), never read-check-then-write in two steps. PUT/PATCH never takes `tenant_id`, `owner_id`, `status` or totals from the body (allowlist per role).
- Route policies: every route declares a rule or an explicit `public` marker; a route without one fails at startup or in CI (deny by default). Generate the list from the router or OpenAPI document. The policy covers every method of the path (GET, PUT, DELETE differ).
- Identity and tenant come from the session or a verified token, never a header, body field or subdomain; re-check membership when users belong to several tenants.
- Same status and body for missing and foreign objects; log the denial with principal, action, object ID.
- Filter lists and search in the query (not after pagination); exports and jobs carry the requesting principal and re-check; batch endpoints check every ID; nested routes scope the child by parent and tenant; signed URLs only after a check, one object, short-lived; caches key on principal or tenant.
- Random IDs and UUIDs reduce guessing, they are not authorization. A share link is a deliberate capability: needs revoke, expiry and a purpose bound.
- Revocation races content: a check must read permission state at least as new as the revocation; keep cached decisions short.

## PostgreSQL row-level security (second layer only)

- `ENABLE` and `FORCE ROW LEVEL SECURITY`; app role not owner, not superuser, no `BYPASSRLS`.
- Policy set = at least one `PERMISSIVE` policy for the app role plus the tenant condition as `RESTRICTIVE`. Restrictive policies only narrow: with no permissive policy every row is denied, legitimate access included (PostgreSQL manual, CREATE POLICY). Template in the tables file.
- Set the tenant per transaction (`SET LOCAL` or `set_config(..., true)`), compare against `nullif(current_setting('app.tenant', true), '')`.
- Views `WITH (security_invoker = true)` (PG 15+); unique and foreign keys include `tenant_id`; cross-tenant admin uses a separate audited role.
- RLS defends against a forgotten WHERE, not against arbitrary SQL from the client. It complements the application check.

## Tests that must exist

- Two-tenant matrix in CI against the real stack: seed tenants A and B with a user, an admin and every resource type; for every route, method and surface run as A against B's objects, assert the uniform denial and re-read B's row to prove no change (PUT and DELETE included).
- Mass assignment: PUT with `tenant_id`/`owner_id` of B is ignored or rejected.
- Route coverage: every registered route has a policy and a matrix entry, otherwise the build fails; new routes cannot skip it.
- Static guard against unscoped `findById(id)` or `WHERE id = ?` on tenant tables outside the repository.
- RLS tests as the app role: tenant set sees only own rows, tenant unset sees 0 rows, a cross-tenant UPDATE or DELETE affects 0 rows while a write whose new row breaks `WITH CHECK` raises an error, and the happy path still returns rows (this catches a restrictive-only policy set that denies everything).
- Revoked membership and role downgrade deny immediately; the happy path works for each role.
- Run the RLS tests twice: on a fresh connection and on a pooled one that earlier ran a session-level `SET app.tenant` (`SET LOCAL` falls back to that value after the transaction).
- Past exposure: search access logs for one principal reading many foreign IDs on GET, PUT and DELETE.

Done when no route lacks a policy, the matrix passes, the RLS tests pass as the app role, and old logs were reviewed.

## Boundaries

Details, RLS measurements, Zanzibar ordering and failure modes: [background](references/background.md); tables and the RLS template: [authorization tables](references/authorization-tables.md). Token verification, password storage, SSRF and database races are separate skills.
