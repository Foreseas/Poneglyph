---
name: prevent-mass-assignment
description: "Stop request JSON/form parameters from writing privileged or server-owned fields on create/update (mass assignment / autobinding / over-posting / CWE-915, OWASP API3 BOPLA write side): never bind req.body onto domain entities; use DTOs or per-action allowlists (create vs update differ); prefer allowlists over denylists because a new sensitive column stays writable under a block-list; reject unknown keys when probing must be visible; keep role, is_admin, balance, owner_id, tenant_id, verified and foreign keys server-assigned; nest allow trees so nested owner/user_id rebinds fail; prove with probes that is_admin and foreign-key reassignment never stick — measured in a Python lab (11/11) covering naive merge escalate, denylist miss on new money field, allowlist/DTO block, create-vs-update permits, reject-unknown, nested owner rebind, and Homakov-shaped user_id reassignment."
metadata:
  version: "1.0.3"
  tags: "mass-assignment, autobinding, auto-binding, over-posting, overposting, cwe-915, bopla, broken-object-property-level-authorization, owasp-api3, dto, data-transfer-object, allowlist, denylist, strong-parameters, strong-params, attr-accessible, fillable, guarded, permitted-params, bindable-fields, update-attributes, is-admin, privilege-escalation, foreign-key-rebind, nested-binding, reject-unknown, schema-validation, spring-initbinder, rails-params-permit, laravel-fillable, django-serializer-fields, jackson-fail-on-unknown, pydantic-extra-forbid"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Rails/Django/Spring API updates User from the full request body. A pen test set is_admin=true and reassigned owner_id on a nested profile. Inventory every create/update binder, replace entity binding with DTOs or per-action allowlists, make unknown keys fail closed on sensitive routes, keep role/balance/foreign keys server-owned, and add regression probes for privilege and ownership fields."
  resources: "references/mass-assignment-tables.md"
---

# Prevent Mass Assignment

Use when designing, reviewing, or fixing any create/update path that maps
HTTP parameters or JSON into a persistent object: Rails
`update`/`assign_attributes`, Spring/`@ModelAttribute` / Jackson into
entities, ASP.NET model binding, Laravel `$fillable`/`$guarded`, Django
serializers / `ModelForm`, Mongoose/`_.pick`, Sequelize/`Object.assign`,
or hand-rolled `entity[k] = body[k]` loops. Also when a scanner or bounty
reports mass assignment, autobinding, over-posting, CWE-915, or OWASP
API3 BOPLA (write side), or when GitHub-style foreign-key rebinding
(`user_id` / `owner_id`) shows up in a report. Inputs are every binder
and serializer for create vs update, which fields are client-editable per
role, which fields are server-owned, and whether unknown keys are dropped
or rejected. Produce a per-endpoint writable-field inventory, DTOs or
allowlists, nested allow trees, and probes that assert privileged fields
never change from the client.

This skill is about *which properties* of an already-authorized object
may be written from the request. *Which object* the caller may touch is
`enforce-object-level-authorization` (BOLA/IDOR). Prototype-chain key
writes in JavaScript are `prevent-prototype-pollution` (CWE-1321 is a
child of CWE-915 but a different mechanism). Unsafe
`unserialize`/`pickle` object graphs are `prevent-insecure-deserialization`.

## Knowledge that changes decisions

- Mass assignment / autobinding is a *framework convenience*: request keys
  become object attributes in one call. The vulnerability is when that
  convenience includes attributes the caller must not set — `role`,
  `is_admin`, `balance`, `price`, `verified`, `tenant_id`, `owner_id`,
  `user_id`, account flags, feature gates. CWE-915 names the weakness;
  OWASP Mass Assignment Cheat Sheet and WSTG Mass Assignment testing are
  the primary catalogs. Lab: naive merge of `{"is_admin": true}` onto a
  user flips `is_admin` while the stored baseline stayed `False`.
- **Allowlist beats denylist.** CWE-915 and Spring's own guidance treat
  `disallowedFields` / `$guarded` / `attr_protected` as fragile: a newly
  added column (`balance_cents`, `is_staff`) is writable until someone
  remembers to extend the block-list. An allowlist (DTO fields,
  `params.permit`, `setAllowedFields`, `$fillable`, serializer `fields`)
  stays closed for unknown names. Lab: denylist of only `is_admin` still
  accepts `balance_cents=9999999`; update allowlist `{email, display_name}`
  keeps role, admin, and balance unchanged.
- **DTOs are the structural fix.** Bind the request to an input type that
  *physically lacks* privileged properties, then map field-by-field in
  application code. The domain entity is never the binder target. OWASP
  recommends this as the architectural default; framework allowlists are
  the fallback when a DTO layer is missing.
- **Create and update permits differ.** Registration may accept
  `password` and never `role`; profile update may accept `display_name`
  and never `password` or `email` without re-auth. One shared
  `UserUpdate` that mirrors the table is how `role` leaks into signup.
  Lab: create allowlist keeps `password`, drops `role: admin`.
- **Nested and dotted binding reassigns ownership.** Homakov → GitHub
  (2012): `public_key[user_id]=4223` on an update reattached an SSH key
  to the rails org because `update_attributes` accepted every column
  including the foreign key (GitHub blog; CVE-2012-2055 class). Nested
  JSON (`{"owner":{"id":4223}}`) and Rails/PHP bracket params are the
  same class. Lab: nested naive merge moves `owner.id` to `4223`; an
  allow tree without an `owner` branch keeps `owner.id=7`; flat allowlist
  `{key}` blocks `user_id` rebind.
- **BOPLA write side vs read side.** OWASP API Security 2023 API3 merges
  former mass assignment and excessive data exposure into Broken Object
  Property Level Authorization. Writable-field control (this skill) and
  response-field filtering (serializers / `@JsonView` / sparse
  fieldsets) are paired controls; fixing only responses still leaves
  `PATCH {"is_admin":true}` open.
- **Silent drop vs reject-unknown.** Dropping unexpected keys hides
  probing; rejecting them (`extra=forbid`, Jackson
  `FAIL_ON_UNKNOWN_PROPERTIES`, OpenAPI request validation) turns
  attacks into visible 4xx and forces schema drift to be intentional.
  Lab: reject-unknown on update allowlist flags `is_admin` and `role`.
- **Object-level auth is not a substitute.** Checking that Alice may edit
  user 7 does not stop Alice from setting user 7's `role=admin`. OLA
  answers *which row*; mass-assignment controls answer *which columns*.
  Run both. GraphQL input types and batch updates need the same
  per-field rules as REST.
- Measured lab (Python 3.13 stdlib, the author's own, files not included):
  eleven checks passed — naive `is_admin` escalate, denylist miss on money
  field, allowlist blocks privilege/money, create drops `role`, reject-unknown
  flags and accepts clean bodies, nested owner rebind + allow-tree fix, flat
  `user_id` rebind + allowlist fix, server-owned fields intact after safe
  update.

## Method

1. Inventory binders. For every create/update/patch (REST, GraphQL
   input, admin form, job that applies a user payload): framework binder
   or hand merge, target type (entity vs DTO), create vs update schema,
   nested objects, and whether unknown keys error or drop.
2. Classify fields per action and role: client-editable, server-owned
   (ids, tenant, owner, role, flags, balances, timestamps, hashes),
   and admin-only (separate privileged endpoint, not a boolean on the
   public DTO).
3. Replace entity binding with DTOs or explicit allowlists. One DTO (or
   `permit` list) per action. Map DTO → entity in code; never
   `update(req.body)` / `Object.assign(entity, body)`.
4. Prefer allowlists; treat denylists as temporary debt. When a new
   column ships, the allowlist stays closed until deliberately opened.
5. Nest deliberately. If nested objects are required, define an allow
   *tree*; omit branches for `owner`, `user`, `tenant`, permissions.
   Forbid client-supplied foreign keys on self-service routes.
6. On sensitive routes, reject unknown properties (schema / OpenAPI /
   pydantic `extra='forbid'` / Jackson fail-on-unknown). Log the key
   names for detection.
7. Keep privileged changes on dedicated, function-authorized endpoints
   (promote user, adjust balance) with their own audit trail — not as
   optional fields on the profile form.
8. Prove with automated probes in CI: (1) `is_admin`/`role` in body →
   unchanged; (2) `balance`/`price` unchanged; (3) `owner_id`/`user_id`/
   nested owner unchanged; (4) unknown key → 4xx where configured;
   (5) create cannot set role; (6) update cannot set password without
   the password-change flow. Pair with OLA two-tenant tests.

## Failure modes

- Binding the ORM model / entity directly in the controller because
  "the form only has three inputs" — attackers add fields.
- One shared allowlist for create and update (password or role leaks).
- Denylist of `is_admin` while `is_staff`, `roles[]`, or `permissions`
  remain bindable.
- Allowlisting `owner_id` or `tenant_id` on self-service updates.
- Nested `profile` / `settings` / `metadata` hashes that are merged
  wholesale ("flexible JSON column").
- Trusting client-side hidden fields or disabled inputs as non-writable.
- Fixing BOLA (row check) and skipping property-level write tests.
- Framework upgrade that re-enables broad binding defaults, or a new
  admin CSV import that reuses the unsafe merge helper.
- Confusing this with prototype pollution: filtering `__proto__` does
  not block `is_admin` on a plain entity merge in Python/Java/Rails.

## References

Primary sources and measured tables:
`references/mass-assignment-tables.md` (CWE-915, OWASP Mass Assignment
Cheat Sheet, OWASP WSTG, OWASP API3:2023 BOPLA, GitHub 2012 / Homakov,
Rails strong parameters / security guide lineage, Spring binding
guidance, local lab results).
