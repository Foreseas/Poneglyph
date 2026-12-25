# Background, measurements and failure modes

Use when code reads or changes a record identified by anything the caller
can send (path or query ID, body field, header, GraphQL argument, file name,
signed link), when a product becomes multi-tenant, when adding roles, admin
or support tooling, sharing or invitations, when a pen test or bug bounty
reports IDOR/BOLA, or when someone proposes row-level security, UUIDs or an
API gateway as the fix. Inputs are the resource types and who may do what
with each, how identity and tenant reach the server, every path that loads
or returns those resources (APIs, exports, search, jobs, webhooks, caches,
storage URLs), the ORM or query layer, and the database roles. Produce an
explicit access model, the enforcement points, the database safety net, and
a negative test matrix.

## Knowledge that changes decisions

Authentication answers who is calling; authorization answers whether this
caller may do this action to this object. Broken access control is OWASP's
number one web risk (Top 10 2021 and 2025, A01) and broken object level authorization
is API1 of the OWASP API Security Top 10 2023. The common failure is not a
missing login check but a correct login check followed by a lookup that
trusts the ID: `findUnique({ where: { id } })`. OWASP notes that comparing
the session's user ID with an ID parameter fixes only a small subset of
cases; the decision has to involve the object's actual owner, tenant or
relationship.

Three different checks hide behind "authorization", and each fails
separately (OWASP API 2023 naming):

- Function level (BFLA, API5): may this role call this operation at all,
  for example an admin route, a bulk delete or an HTTP method the UI never
  sends.
- Object level (BOLA/IDOR, API1, CWE-639): may this caller act on this
  particular record.
- Property level (BOPLA, API3): which fields may this caller see and set;
  mass assignment of `role`, `tenant_id`, `owner_id`, `price` or `verified`
  and responses that serialize the whole row are both here.

Mechanisms that decide correctly:

- A decision function `can(subject, action, object)` evaluated where the
  object is loaded, not only at the route. Route middleware knows the path
  and the role but not who owns record 4711; resolvers, services and jobs
  that load objects without the route never see that middleware.
- Scoped lookup instead of load-then-check where possible: query by
  `(tenant_id, id)` or through the owning parent so a foreign ID returns no
  row. Load-then-check also works but every caller must remember the check,
  and list and search endpoints need a filter, not a per-row check after
  pagination (which leaks counts and breaks page sizes).
- Tenant and identity come from the server-side session or a verified token,
  never from a request header, body field or subdomain the client controls,
  and are re-validated against membership when a user can belong to several
  tenants.
- Deny by default: a new endpoint, field, resource type or role has no
  access until a rule grants it. Permissive defaults in frameworks change
  between versions, so the rule set is explicit and tested (OWASP
  Authorization Cheat Sheet).
- Model choice follows the question asked. Roles answer function-level
  questions; object-level questions are about attributes (ABAC) or
  relationships (ReBAC: owner, member of the org that owns it, shared with).
  Role explosion (`hasAnyRole(SUPERUSER, ADMIN, ACCT_MANAGER)`) is the sign
  that object rules were squeezed into roles. Zanzibar-style systems
  (OpenFGA, SpiceDB) store relation tuples like `doc:readme#viewer@user:11`
  and evaluate inheritance with userset rewrites.

Identifiers are not secrets. Random IDs reduce enumeration but leak through
URLs, logs, referrers, shared links, exports and other users; OWASP lists
unpredictable IDs only as an addition to checks. UUIDv1 is time plus a node
that stays the same and a clock sequence: three IDs generated in a row on
Python 3.13.5 differed only in the time field by 90 to 260 ticks of 100 ns.
On Windows (Python 3.14.5) each ID also got a new random clock sequence of 14
bits, with gaps of 44 to 133 ticks after the first one. That leaves one to two
million candidates for the ID after a known one, not the 2^122 of UUIDv4.
Hiding IDs
behind per-session indirect references helps only where the object is not
otherwise shared.

Capability links are the deliberate exception to "identifiers are not
secrets". A share link, invitation link or download URL that carries an
unguessable value authorizes whoever holds it, by design, so use from
another session is not a bug in itself. It becomes one when the capability
is discoverable (listed, logged, sent in a Referer, indexed), stays alive
past its lifecycle (after revoke, expiry, ownership transfer or a state
change) or grants more than its purpose (a read link that allows writes,
one document's link that opens its siblings). The decision context also
covers object state, channel and purpose, not only subject and object: an
edit allowed while an invoice is a draft is not allowed once it is posted,
and a capability minted for one export is not a general API credential.

Response semantics leak too. Returning 403 for an existing foreign object
and 404 for a missing one turns every endpoint into an existence oracle;
return the same status and body for "not found" and "not yours" unless the
caller may know the object exists. Error messages, timing of expensive
loads, counts in list metadata and unique-constraint errors leak the same
way.

Permission changes race content changes. Google's Zanzibar paper names the
"new enemy" problem: Alice removes Bob from a folder, then adds a new
document; if the check for Bob is evaluated against a permission snapshot
older than the content, Bob sees the new document. Zanzibar stores a
consistency token (zookie) with each content version and evaluates later
checks at a snapshot at least that fresh. Any cached decision, replicated
ACL store or long-lived token has the same exposure; the PostgreSQL manual
shows the same race for a policy whose sub-select reads a privilege table
under READ COMMITTED with `SELECT ... FOR UPDATE`.

PostgreSQL row-level security (RLS) is a strong second layer and a weak
only layer. Behaviour measured on PostgreSQL 17.11 (details in
`references/authorization-tables.md`):

- The table owner bypasses RLS unless the table has `FORCE ROW LEVEL
  SECURITY`; superusers and `BYPASSRLS` roles always bypass it. An app that
  connects as the migration or owner role gets no protection at all.
- A plain view runs with its owner's rights: querying a default view owned
  by the table owner returned both tenants' rows to a role that saw only its
  own through the base table. `WITH (security_invoker = true)` (PG 15+)
  applied the caller's policies.
- Unique, primary key and foreign key checks bypass RLS by design. A global
  `UNIQUE(email)` told tenant A that `b@x` exists in tenant B; a
  single-column foreign key let tenant A attach a comment to tenant B's
  invoice. Unique keys scoped as `(tenant_id, ...)` and composite foreign
  keys `(tenant_id, invoice_id)` closed both.
- Policy variables set with `SET` survive the transaction on a pooled
  connection: the next request that forgot to set a tenant saw the previous
  tenant's rows. `SET LOCAL` (or `set_config(..., true)`) reset at commit.
  After a custom setting was used once in a session,
  `current_setting('app.tenant', true)` returned an empty string, not NULL;
  a `::uuid` cast then errors, so wrap it as `nullif(..., '')`.
- Any SQL running in the session can `SET app.tenant` to another value, so a
  tenant variable defends against forgotten WHERE clauses, not against SQL
  injection or arbitrary SQL from the client. Setups that expose the
  database to clients (PostgREST, Supabase) let a trusted gateway set the
  claims from a verified JWT and never give the client raw SQL.
- Permissive policies are OR-ed. Adding a "support can read" policy opened
  every tenant to a session that set the support flag; making the tenant
  condition a `RESTRICTIVE` policy (AND-ed) kept support inside the tenant.
  A restrictive policy only narrows what a permissive one grants: with no
  `PERMISSIVE` policy for the command PostgreSQL denies every row, so the
  working setup is one permissive policy for the app role plus the
  restrictive tenant policy (PostgreSQL manual, CREATE POLICY).
- A `FOR ALL` policy's `USING` doubles as `WITH CHECK`: moving a row to
  another tenant or inserting a foreign tenant's row failed, and updating a
  foreign row by ID silently affected 0 rows.

## Method

1. Inventory. List resource types, actions and actors (anonymous, user,
   tenant admin, support, service, job). For every endpoint, resolver,
   export, webhook handler, queue consumer and storage URL generator, record
   which objects it loads, by which identifier, and where that identifier
   comes from. Mark every place an ID from the caller reaches a query.
2. Write the access model as data or code, not prose: for each resource and
   action, the rule over subject attributes, object attributes and
   relationships. Decide function-level rules (roles), object-level rules
   (ownership, tenant, membership, sharing) and property-level rules
   (readable and writable fields per role) separately. Default is deny.
3. Choose the enforcement point closest to the data that every path shares:
   a repository or service method that takes the authenticated context and
   scopes the query (`where tenant_id = ctx.tenant and id = :id`), an ORM
   extension that refuses unscoped queries on tenant tables, or a policy
   engine call (`can(ctx, "invoice:read", invoice)`) inside the loader.
   Route middleware stays for function-level checks only.
4. Fix lists and side doors with filters, not post-filtering: search
   indexes carry tenant and ACL fields and are queried with them; exports
   and jobs carry the requesting principal and re-check at run time;
   GraphQL authorizes in each resolver or data loader, including nested
   fields and `node(id:)` lookups; batch endpoints check every ID;
   presigned or signed URLs are minted only after a check, scoped to one
   object, short-lived and not reusable across tenants; caches key on the
   principal or tenant when the content depends on it.
5. Handle properties: bind input through an allowlist per role (never
   `update(req.body)`); derive `tenant_id`, `owner_id` and status fields on
   the server; serialize responses through per-role views instead of the
   model.
6. Make denial uniform: same status and body for missing and foreign
   objects, no counts or existence hints in errors, log the denial with
   principal, action and object ID for detection.
7. Add the database layer if you use one: enable and `FORCE` RLS on every
   tenant table, connect the app with a non-owner role without `BYPASSRLS`,
   add one `PERMISSIVE` policy for the app role and make the tenant condition
   a `RESTRICTIVE` policy beside it (restrictive policies alone deny every
   row), set the tenant with
   `SET LOCAL`/`set_config(..., true)` inside each transaction, compare
   against `nullif(current_setting(..., true), '')`, create views with
   `security_invoker = true`, scope unique keys and foreign keys by
   `tenant_id`, and give cross-tenant admin work a separate audited role
   rather than a flag in the session.
8. Order permission changes: when revoking access matters for content
   written afterwards, make the content check read a permission state at
   least as new as the revocation (same transaction, a version or token
   stored with the content, or cache invalidation on revoke before
   acknowledging it); keep cached decisions and token lifetimes short.
9. Prove it with a negative matrix: seed tenant A and tenant B, each with a
   regular user, an admin and objects of every type; for each surface
   (endpoint, resolver, export, search, job, URL) and each action, run as
   A against B's objects and assert denial with the uniform response and no
   side effect; also test mass-assignment fields, role downgrade, revoked
   membership, and that the happy path still works. Run it in CI and on
   every new endpoint; a route without a matrix entry fails the build.

## Boundaries and failure modes

- Checking only that the caller is authenticated, or only the route role,
  is the root of most IDOR reports; the object was never part of the
  decision.
- Comparing `req.params.userId` with the session user covers user-owned
  objects only; tenant-owned, shared, nested and parent-child objects need
  their own rules (a valid comment ID under a foreign invoice).
- Trusting a tenant header, subdomain or body field because "the frontend
  sets it" is client-side authorization.
- UUIDs, hashids or encrypted IDs without a check are obscurity; IDs leak
  through shares, logs and other users.
- Post-filtering pages after the query leaks counts and returns short or
  empty pages; filter in the query.
- Background jobs and exports that run as a service account with no record
  of the requesting principal bypass every request-time check.
- RLS as the only layer fails silently when the app connects as owner, a
  view runs as owner, a key constraint leaks existence, a pooled connection
  keeps the last tenant, or a second permissive policy is added.
- Caching an authorization decision or full response without the principal
  in the key serves one tenant's data to another.
- Distinguishing 403 from 404 for foreign objects enables enumeration.
- Share and invitation links without revocation, expiry or a purpose bound
  turn a deliberate capability into a permanent bypass; equally, reporting
  intended bearer access as IDOR misreads the model.
- Long-lived tokens carrying roles keep revoked privileges until expiry; see
  the JWT verification skill for token scoping.
- This skill covers deciding and enforcing who may access which objects.
  Token verification, password storage, webhook signatures, SSRF-safe
  fetching and database race conditions are separate skills.

## Sources

- OWASP API Security Top 10 2023: API1 Broken Object Level Authorization
  (scenarios, "comparing the user ID ... isn't a sufficient solution"),
  API3 Broken Object Property Level Authorization, API5 Broken Function
  Level Authorization.
- OWASP Authorization Cheat Sheet (deny by default, validate on every
  request, prefer ABAC/ReBAC over RBAC, lookup IDs not accessible even when
  guessed, CWE-639, static resources, logging, tests) and OWASP Top 10 2021
  A01 Broken Access Control.
- Pang et al., "Zanzibar: Google's Consistent, Global Authorization System",
  USENIX ATC 2019: relation tuples, userset rewrites, new enemy problem,
  zookies, snapshot evaluation, decision caching with snapshot timestamps.
- PostgreSQL 17 documentation 5.9 Row Security Policies (owner and
  BYPASSRLS bypass, FORCE, default deny, permissive OR vs restrictive AND,
  implicit WITH CHECK, referential checks bypass RLS as covert channel,
  sub-select race under READ COMMITTED), CREATE VIEW security_invoker.
- Earlier internal notes on access control and auto-created accounts (decision context beyond subject and object, bearer
  capabilities that become flaws only past their discoverability,
  lifecycle or purpose).
- OWASP Top 10:2025 A01 Broken Access Control (still ranked first).
- PostgreSQL 17.12 release, CVE-2026-120154 (RLS read via ON CONFLICT) and CVE-2026-16237 (updatable view condition bypassed via ON CONFLICT), both fixed on 2026-11-12 in versions 14 to 18. Also: `TRUNCATE` and `REFERENCES` privileges are not subject to row security; the app role should not hold them on tenant tables.
- Local measurements on PostgreSQL 17.11 and Python 3.13.5 (October 2026),
  recorded in `references/authorization-tables.md`.
- GitHub SKILL.md files reviewed: waisihnyun/codex-tenantproof-skill
  (tenant-scoped lookup plus cross-tenant regression test, adopted as the
  test idea), sickn33 saas-multi-tenant (RLS with SET LOCAL, but no FORCE,
  view, key-constraint or restrictive-policy caveats), yaklang
  idor-broken-object-authorization and samugit83 idor_bola_exploitation
  (attacker playbooks; their two-account swap informs the test matrix).
