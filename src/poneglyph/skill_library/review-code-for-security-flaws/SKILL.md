---
name: review-code-for-security-flaws
description: "Security-review your own application code before a release by inventorying every entry point (routes, webhooks, uploads, jobs, queue consumers, admin and CLI functions), sketching data flows and trust boundaries with STRIDE, ranking candidates by impact and reachability, tracing untrusted input from source to sink for the recurring OWASP Top 10 and CWE Top 25 classes (injection, XSS, path traversal and uploads, CSRF, SSRF, deserialization, authentication and secrets, crypto, misconfiguration, dependencies, logging, resource exhaustion, memory safety), proving each finding with a failing test before fixing, recording dismissed false positives with a reason, and leaving regression tests. Background knowledge for reviewing code you own, not a command playbook; access control is covered by enforce-object-level-authorization."
metadata:
  version: "1.0.2"
  tags: "security-code-review, security, appsec, secure-code-review, code-review, security-review, pre-release-review, defensive-security, threat-modeling, stride, microsoft-stride, data-flow-diagram, dfd, trust-boundary, attack-surface, entry-points, entry-point-inventory, source-to-sink, taint-analysis, risk-prioritization, impact, reachability, owasp-top-10, owasp-top-10-2021, cwe-top-25, cwe-top-25-2024, owasp-asvs, asvs-5, owasp-code-review-guide, injection, sql-injection, cwe-89, command-injection, cwe-78, cwe-77, code-injection, cwe-94, xss, cross-site-scripting, cwe-79, path-traversal, cwe-22, zip-slip, file-upload, cwe-434, csrf, cwe-352, ssrf, cwe-918, deserialization, cwe-502, xxe, cwe-611, authentication, cwe-287, cwe-306, hard-coded-credentials, cwe-798, secrets-in-code, cryptographic-failures, weak-crypto, security-misconfiguration, debug-mode, cors, security-headers, vulnerable-dependencies, outdated-components, sca, supply-chain, lockfile, logging-failures, information-exposure, cwe-200, error-handling, resource-consumption, cwe-400, denial-of-service, input-validation, cwe-20, memory-safety, cwe-787, cwe-125, cwe-416, cwe-190, broken-access-control, owasp-a01, regression-test, security-regression-test, reproduce-finding, false-positive, triage, variant-analysis, review-checklist, review-mistakes"
  requires: "code-reading, test-execution"
  example-task: "Before releasing v2 of our Flask + Celery + Postgres app we want a security review of our own code. New in this release: a Stripe webhook handler, avatar uploads stored on disk, a 'fetch preview for URL' feature, a nightly CSV import job and an admin page for refunds. Find the weaknesses that matter most, prove each one with a failing test, fix it, and leave regression tests that keep it fixed."
  resources: "references/security-review-tables.md"
  status: "verified"
  verified-by: "compared categories, CWE mappings and ranks with the OWASP Top 10:2025 pages and the CWE Top 25 2026 with its key insights, STRIDE and data-flow elements with the OWASP Threat Modeling Cheat Sheet and the Microsoft Threat Modeling Tool docs, chapters with ASVS 5.0.0 and the statement on scanners with the OWASP Code Review Guide v2.0"
  sources-checked: "2026-12-25"
  not-checked: "the prioritization grid, the finding record and the list of typical mistakes are own method without an outside source; tests were not executed"
---

# Review code for security flaws

Use when your own application (or a change to it) is about to be released,
when a feature adds a new way for data to enter (route, webhook, upload,
import job, message consumer, admin tool, URL fetcher), when dependencies or
deployment configuration change, or when a scanner, pen test or bug report
needs to be turned into confirmed, fixed and tested findings. Inputs are the
code and its diff, the routing and job configuration, deployment and
framework settings, the dependency manifests and lockfiles, and an idea of
which data is valuable. Produce an entry-point inventory, a short threat
model, a prioritized list of candidates, confirmed findings each with a
reproducing test and a fix, and a record of what was dismissed and why.

## Knowledge that changes decisions

A security review is not reading files top to bottom. It follows untrusted
data from where it enters (a source) to where it does something powerful (a
sink: a query, a shell, a template, a file path, an outbound request, a
deserializer, a redirect, a log line) and asks what stands in between. Most
findings are a missing or wrong control on one such path; most misses come
from paths nobody listed. The OWASP Code Review Guide makes the same point:
scanners locate known patterns exactly, but flaws in business logic and
design stay untouched by them; a person has to understand the context.

### Threat model before you read code

Threat modeling answers four questions (OWASP Threat Modeling Cheat Sheet,
after the Threat Modeling Manifesto): what are we working on, what can go
wrong, what are we going to do about it, did we do a good enough job.
Microsoft's Threat Modeling Tool, part of the Security Development
Lifecycle, models the system as a data-flow diagram: external interactors
(users, browsers, payment providers), processes (web app, worker), data
stores (database, object storage, cache, configuration files), data flows
between them, and trust boundaries. A trust boundary is drawn wherever the
level of trust changes:
browser to server, internet to internal network, tenant to tenant, web tier
to worker via a queue, your code to a third-party API, user upload to the
file system. Bugs cluster on flows that cross a boundary.

STRIDE is the checklist for each element and flow that crosses a boundary.
Each category violates one security property (property names from the
OWASP cheat sheet):

- Spoofing (authentication): can someone act as another user, service or
  webhook sender? Unsigned webhooks, a trusted `X-User-Id` header, a job
  that trusts whoever enqueued it.
- Tampering (integrity): can data be changed in transit or at rest by
  someone who should not? Client-side prices, unsigned cookies, writable
  upload paths, mass assignment.
- Repudiation (accounting; Microsoft calls the counter non-repudiation):
  can someone deny an action because nothing recorded it? Refunds, role changes and deletions without an audit trail.
- Information disclosure (confidentiality): stack traces, verbose errors,
  secrets in logs, over-wide API responses, directory listings.
- Denial of service (availability): unbounded uploads, page sizes,
  regexes, decompression, expensive queries reachable anonymously.
- Elevation of privilege (authorization): a user reaching admin functions or
  another tenant's data, code execution through injection or
  deserialization.

The entry-point inventory is the backbone of the review. List every:

- HTTP route and method, including ones the UI never calls, API versions
  still deployed, GraphQL operations, websocket messages and health or debug
  endpoints;
- inbound webhook and callback (payment, OAuth, CI, chat platforms);
- upload and import path (avatars, CSV or ZIP imports, document
  conversion), plus where the file ends up and who can fetch it;
- background job, queue consumer, scheduled task and CLI command, with the
  identity it runs as and where its arguments come from (a job argument
  written by a web request is still user input);
- admin and support function, impersonation and feature flag;
- outbound call whose target or content the user influences (URL previews,
  webhooks you send, PDF renderers that fetch resources);
- configuration surface: environment variables, framework settings, CORS,
  cookie flags, headers, infrastructure files.

For each entry, note who can reach it (anonymous, any user, tenant admin,
staff, internal only), which data it touches and which controls apply
(authentication, authorization, validation, rate limit, signature). An entry
with an empty controls column is a candidate before you read a line of its
code.

### Prioritize by impact and reachability

Review time goes where impact times reachability is highest, not where the
code is ugliest.

- Reachability: anonymous from the internet, then any registered user (and
  sign-up is open?), then privileged users, then internal only. "Internal"
  and "admin only" lower the rank but are not "unreachable": SSRF reaches
  internal services, CSRF and stored XSS make an admin's browser act, and a
  compromised low-privilege account is a common starting point.
- Impact: code execution or full data access first, then cross-user or
  cross-tenant data access, account takeover and money movement, then
  integrity of single records, then availability and information leaks of
  low-value data. Personal, payment, credential and secret data raise
  impact.
- Exploit preconditions lower the rank only when they are real: requiring a
  victim click, a race window, a rare configuration or knowledge of an ID
  (IDs leak; do not count them as a secret).
- Rank new and changed entry points above untouched old code for a release
  review, but include old code that the change now feeds with new data.

### Weakness classes: where they hide, how to spot, how to fix, how to test

The OWASP Top 10:2025 (A01 Broken Access Control, which now includes SSRF,
A02 Security Misconfiguration, A03 Software Supply Chain Failures, A04
Cryptographic Failures, A05 Injection, A06 Insecure Design, A07
Authentication Failures, A08 Software or Data Integrity Failures, A09
Security Logging and Alerting Failures, A10 Mishandling of Exceptional
Conditions) groups risks; the CWE Top 25 2026 ranks concrete weaknesses
behind 81,550 CVE records (top five: CWE-79 XSS, CWE-78 OS command
injection, CWE-89 SQL injection, CWE-306 missing authentication, CWE-284
improper access control). The numbers change between editions (injection was
A03 in 2021), so always name the edition. A fall in the ranking is not an
all-clear: CSRF went from 3rd to 44th in 2026 because the new formula
weighs known exploitation more. Use both as a coverage check, not as the
whole review. The table version with more detail is in
`references/security-review-tables.md`.

Injection: SQL (CWE-89), OS command (CWE-78, CWE-77), code (CWE-94), part
of A05.
- Where: string-built queries (`f"... {x}"`, template literals,
  concatenation), ORM escape hatches (`raw`, `$queryRawUnsafe`, `literal`,
  `extra`), dynamic `ORDER BY` or column names, `shell=True`, `exec`,
  `system`, `eval`, template engines rendering user-supplied templates.
- Signal: user data in the code or command string rather than in a separate
  parameter or argument list.
- Fix: parameterized queries; identifiers through an allowlist map
  (`{"date": "created_at"}`); argument arrays without a shell
  (`execFile`, `subprocess.run([...])`) or a library instead of a command;
  never evaluate user input as code.
- Test: inputs containing `'`, `"`, `;`, `--`, `$()`, backticks and
  newlines are treated literally (query returns the literal match or none,
  no error, no extra command run); an unknown sort key is rejected.

Cross-site scripting (CWE-79, A05).
- Where: `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `|safe`,
  `mark_safe`, `Html.Raw`, triple-stash templates, `href`/`src` built from
  input (`javascript:` URLs), JSON embedded in inline scripts, Markdown
  rendering, error pages echoing input, uploaded HTML or SVG served from the
  app origin.
- Signal: any place that turns off auto-escaping or writes into a context
  the escaper does not cover (attribute, URL, script, style).
- Fix: keep framework auto-escaping on; encode for the actual context;
  sanitize rich HTML with a maintained sanitizer; allow only `http(s)` URL
  schemes; serve user files from a separate origin or as attachments; add a
  Content Security Policy as a second layer, not as the fix.
- Test: render the view with `<script>`, `"><img src=x onerror=...>` and
  `javascript:` inputs and assert the output is escaped or stripped.

Access control (A01; CWE-862, CWE-863, CWE-639). This is the most frequent
serious finding in web apps. Checklist in brief: every entry point decides
on the specific object, not only on login or role; identity and tenant come
from the server side; writable fields are allowlisted; jobs, exports,
search and signed URLs carry the principal. The full model, the database
layer and the two-tenant negative test matrix are in the
`enforce-object-level-authorization` skill; use it instead of repeating it
here.

Path traversal and dangerous uploads (CWE-22 under A01, CWE-434 under
A06).
- Where: `open(base + name)`, `path.join(dir, req.params.file)`, download
  endpoints, archive extraction (zip slip), upload handlers that keep the
  client's file name or trust its extension or `Content-Type`.
- Signal: a client-provided name reaches a file system call. Joining does
  not protect: Python's `os.path.join` drops earlier parts when a later one
  is absolute, and `..` survives joins.
- Fix: store under server-generated names and keep the original name as
  metadata; if a name must be used, resolve the canonical path and require
  it to be inside the base directory (compare with a trailing separator);
  check archive entries the same way; validate content type by content,
  limit size, store outside the web root, serve with
  `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`.
- Test: `../`, `..\`, URL-encoded and absolute paths, archive entries with
  `../` are rejected and nothing is written or read outside the base; an
  `.html` or `.svg` disguised as `.png` is not served inline.

CSRF (CWE-352, mapped under A01).
- Where: state-changing endpoints authenticated by cookies, especially
  custom endpoints outside the framework's form helpers, `GET` handlers that
  change state, CSRF middleware exempted "temporarily", CORS that reflects
  any origin with credentials.
- Fix: framework CSRF tokens on every state-changing request,
  `SameSite` cookies as an additional layer, no state change on `GET`,
  explicit CORS allowlist.
- Test: a state-changing request without a token, or with a foreign
  `Origin`, is rejected and changes nothing.

Server-side request forgery (CWE-918, A01; its own category A10 until 2021).
- Where: URL previews, image fetch by URL, webhook targets set by users,
  PDF or HTML renderers, import from URL, OAuth or OpenID metadata
  discovery with user-supplied issuers.
- Signal: a user-influenced URL or host reaches an HTTP client.
- Fix: allowlist schemes and, where possible, hosts; resolve the name,
  reject loopback, private, link-local (cloud metadata at
  `169.254.169.254`) and other internal ranges, and connect to the address
  you checked so DNS cannot change between check and use; re-check every
  redirect or disable redirects; run fetchers with no access to internal
  networks where the platform allows.
- Test: `http://127.0.0.1`, `http://169.254.169.254/`, IPv6 loopback,
  decimal-encoded IPs, a hostname that resolves to a private address (stub
  the resolver) and a redirect to an internal address are all refused.

Unsafe deserialization and integrity (CWE-502, A08; XML external entities
CWE-611 sits under A02).
- Where: `pickle`, `yaml.load` with an unsafe loader, Java native
  serialization, .NET `BinaryFormatter`, PHP `unserialize`, objects in
  cookies or caches, XML parsers with DTDs enabled, update or plugin
  downloads without signature checks, CI pipelines that run untrusted code
  with secrets.
- Fix: data-only formats (JSON) with schema validation, safe loaders
  (`yaml.safe_load`), signed and verified payloads where objects must
  travel, DTDs and external entities disabled, pinned and verified
  artifacts.
- Test: a crafted serialized object or YAML tag is rejected without side
  effect; an XML document with an external entity is rejected or the entity
  is not resolved.

Authentication and secrets (A07; CWE-287, CWE-306, CWE-798).
- Where: a critical function without any authentication (CWE-306: internal
  admin route, metrics, debug, job trigger), login without rate limiting or
  lockout, session not rotated on login, password reset tokens that are
  guessable, long-lived or reusable, credentials and API keys in source,
  tests, Dockerfiles or example configs.
- Fix: authentication required by default at the router with explicit
  public exceptions; rotate session on login and privilege change; reset
  tokens random, single use and short-lived; secrets from the environment or
  a secret manager, rotated once they were committed. Password storage and
  token verification have their own skills (`store-and-verify-passwords`,
  `verify-jwt-tokens`).
- Test: a route-inventory test asserts that every route not on the public
  list returns 401 without a session; a reset token works once; the app
  refuses to start when a required secret is missing instead of using a
  default; a secret scanner runs in CI.

Cryptographic failures (A04; CWE-327, CWE-328, CWE-330, CWE-319).
- Where: home-made crypto, MD5 or SHA-1 for passwords or signatures,
  `Math.random`/`random` for tokens, ECB mode, static IVs, TLS verification
  turned off (`verify=False`, `rejectUnauthorized: false`), sensitive data
  stored or sent in clear, comparing secrets with `==`.
- Fix: platform libraries with current defaults, a CSPRNG for tokens,
  authenticated encryption, TLS verification on, constant-time comparison
  for MACs and tokens.
- Test: token generator uses the secure source (inject and assert, or
  check length and alphabet); HTTP clients reject an invalid certificate in
  an integration test; a tampered ciphertext or MAC fails.

Security misconfiguration (A02).
- Where: debug mode or verbose errors in production, default credentials,
  permissive CORS, missing cookie flags (`Secure`, `HttpOnly`, `SameSite`),
  missing security headers, open admin consoles, public buckets, sample
  routes left enabled, differences between dev and prod settings.
- Signal: configuration is code; review the production values, not the
  defaults in the repo.
- Fix: secure production defaults that development explicitly loosens,
  configuration validated at startup.
- Test: production settings load with debug off; an error response
  contains no stack trace; an unknown `Origin` is not reflected; session
  cookies carry the expected flags.

Vulnerable and outdated components (part of A03, software supply chain).
- Where: manifests without lockfiles, unpinned base images, abandoned
  packages, copied-in vendored code, transitive dependencies.
- Fix: committed lockfiles, a dependency audit in CI that fails on known
  vulnerabilities above an agreed severity, scheduled updates; for each
  advisory, check whether the vulnerable function is actually reachable
  before deciding urgency, but do not leave it unpatched only because it
  seems unreachable today.
- Test: the CI audit job itself; for a patched advisory that affected your
  usage, a test that exercises the previously vulnerable call.

Logging, errors and information exposure (A09; CWE-200 is mapped under
A01, error messages with sensitive data CWE-209 and failing open CWE-636
under A10).
- Where: no audit events for logins, failures, role changes, refunds and
  deletions; secrets, tokens, passwords or personal data written to logs;
  user input written to logs unescaped (log injection); exceptions that
  fail open (`except: pass` around an authorization or signature check).
- Fix: structured audit events for security-relevant actions, redaction at
  the logger, encoded log fields, fail closed on errors in security checks.
- Test: capture logs during login and assert the event exists and no
  password or token appears; force the check to throw and assert the
  request is denied.

Resource consumption (CWE-400).
- Where: unbounded request bodies, uploads, page sizes, batch sizes,
  recursion, decompression, regexes with nested quantifiers, expensive
  anonymous endpoints.
- Fix: limits at every layer (body size, page size cap, timeouts, rate
  limits); see `prevent-regex-denial-of-service` and `design-rate-limits`.
- Test: an oversize body returns 413; `limit=1000000` is capped; a
  known catastrophic regex input completes within a time budget.

Input validation (CWE-20) is cross-cutting: validate type, length, range
and format at the boundary with a schema, but do not rely on it as the fix
for injection or XSS; those need correct handling at the sink.

Memory safety (CWE-787, CWE-125, CWE-416, CWE-476, CWE-190, CWE-119) matters
when your code includes C, C++, `unsafe` blocks or native extensions: review
length arithmetic, buffer indexing and object lifetimes, build tests with
sanitizers and fuzz the parsers. In memory-safe languages the same CWEs
reach you through native dependencies, which is a component question.

Insecure design (A06) and business logic are found by the threat model, not
by grepping: negative quantities, skipped workflow steps, replayed
webhooks, coupon stacking, two concurrent refunds. Race conditions have
their own skill (`prevent-database-race-conditions`); webhook signatures
and replay have `deliver-and-verify-webhooks`.

### Verify instead of guessing

A candidate becomes a finding only when a test shows it. The loop:

1. Write the smallest test that demonstrates the weakness against your own
   code in a local or test environment: an HTTP-level test through the real
   router and middleware where possible, plus a unit test for the helper.
   Run it against the unfixed code and watch it fail for the security reason
   (the foreign record is returned, the literal quote breaks the query, the
   file outside the base is read). A test that passes on the vulnerable
   code proves nothing.
2. Fix the root cause at the sink or the shared control, not by blocking
   the one payload in the test.
3. Run the test green, then the full suite to catch broken happy paths.
4. Variant analysis: search for the same pattern elsewhere (the same raw
   query helper, every other `open()` with request data, every other
   exempted CSRF route) and add cases for each.
5. Keep the test in CI and name it after the weakness so a revert shows up
   as a security regression.

Discard false positives with a written reason, after checking:

- Is the value really attacker-controlled? Trace it back to the source; a
  constant or a server-generated ID is not input, but a value read back from
  the database or a job argument may originally have come from a user.
- Does a control already neutralize it? A bound parameter, framework
  auto-escaping in the actual context, a canonical-path check. Confirm the
  control applies on this path, not just somewhere.
- Is the code reachable in production? Dead code, test fixtures and
  disabled routes are lower priority, but feature flags and old API
  versions often are reachable.
- Does production configuration change the answer?

"Unreachable" and "only admins" go in the record with the reason, so the
next reviewer can challenge them when the code around them changes.

### Typical review mistakes

- Reading only the happy path. Bugs live in error branches, retries,
  defaults, empty and oversize inputs, partial failures and the second call
  of an idempotent operation.
- Reviewing the diff without its context: a harmless-looking change can
  feed new data into an old sink, remove a decorator, or reorder
  middleware.
- Ignoring configuration, infrastructure files and dependencies because
  they are "not code".
- Trusting the frontend: validation, hidden fields and disabled buttons in
  the UI are not controls.
- Treating authentication as authorization.
- Stopping at the first finding in a file or class instead of doing
  variant analysis.
- Accepting a scanner result, or dismissing one, without tracing it.
- Fixing by denylist (strip `<script>`, block `../`) instead of fixing the
  sink.
- Closing a finding without a regression test, or with a test that never
  failed on the vulnerable code.
- Forgetting non-HTTP entry points: jobs, consumers, CLI tools, webhooks,
  scheduled imports.
- Letting severity follow how embarrassing the bug looks rather than impact
  and reachability.

## Method

1. Scope. Name the release, the diff, the components and the data classes
   (credentials, payment, personal, secrets, tenant data). Review only code
   and environments you own; reproduce against local or test instances with
   test data.
2. Inventory entry points from the router, job and queue registrations,
   webhook config, upload handlers, admin modules, CLI commands and
   outbound HTTP clients; record reachability, data touched and controls
   per entry.
3. Sketch the data-flow diagram with trust boundaries and run STRIDE over
   every element and flow that crosses one. Write each threat as "actor
   can do X to Y because Z is missing".
4. Rank candidates by impact and reachability; take new and changed entry
   points first.
5. For each high-ranked flow, trace source to sink and check the weakness
   classes that apply to that sink, using the tables in
   `references/security-review-tables.md`. Delegate access-control depth to
   `enforce-object-level-authorization`.
6. Review production configuration, secrets handling and the dependency
   audit as separate passes; they do not show up in a code trace.
7. Verify each candidate with a failing test, triage false positives with a
   written reason, fix at the root, re-run, and do variant analysis.
8. Record each finding: class and CWE, location, entry point, reachability,
   impact, the test name, the fix commit and the status. Keep the dismissed
   list next to it.
9. Before release: all confirmed findings above the agreed severity are
   fixed with green regression tests, accepted risks are written down with
   an owner, and the inventory is updated so the next review starts from it.

## Boundaries and failure modes

- A review samples the code; it cannot prove the absence of bugs. Combine
  it with tests in CI, dependency audits and, for high-value systems, an
  external assessment.
- Lists like the OWASP Top 10 and CWE Top 25 are coverage aids based on
  frequency and severity in public data; your app's top risk may be a
  business-logic flaw that no list names.
- A threat model that is not updated when entry points change goes stale;
  regenerate the inventory from code where possible.
- A fix without a test regresses silently on the next refactor.
- Dismissed findings without a reason are re-found and re-argued every
  review.
- This skill is about reviewing your own code defensively. Object-level
  authorization, password storage, JWT verification, webhook signatures,
  rate limits, regex denial of service and database race conditions are
  separate skills; `security-hunt-reasoning` covers deciding where a
  running application is most likely weak, forming and confirming
  hypotheses, and bounding coverage and findings.

## Sources

- OWASP Top 10:2025, https://top10.owasp.org/2025/ (A01 to A10 categories and
  their CWE mappings, for example CWE-22, CWE-200, CWE-352 and CWE-918 under
  A01, CWE-611 under A02, CWE-20, CWE-79, CWE-89 and CWE-94 under A05, CWE-434
  under A06, CWE-306 and CWE-798 under A07, CWE-502 under A08).
- MITRE CWE Top 25 Most Dangerous Software Weaknesses 2026,
  https://cwe.mitre.org/top25/ (ranking and key insights, 81,550 CVE records;
  a new edition appears every year).
- Microsoft Threat Modeling Tool documentation, "Threats" (STRIDE
  categories and their descriptions, part of the Microsoft Security
  Development Lifecycle) and "Feature overview" (stencils: process,
  external interactor, data store, data flow, trust boundary).
- OWASP Threat Modeling Cheat Sheet (four questions after the Threat
  Modeling Manifesto, DFDs with trust boundaries, STRIDE table with the
  violated property per category).
- OWASP Code Review Guide v2.0 (2017): why and how of code reviews,
  strengths and limits of scanners, vulnerability chapters A1 Injection to
  A10 Unvalidated Redirects and Forwards, reviewer checklist in the appendix.
- OWASP Application Security Verification Standard 5.0.0 (chapters V1
  Encoding and Sanitization through V17 WebRTC, for example V5 File
  Handling, V8 Authorization, V13 Configuration, V16 Security Logging and
  Error Handling; cite requirements with the version, as in
  `v5.0.0-1.2.5`) as the requirement list a review can verify against.
