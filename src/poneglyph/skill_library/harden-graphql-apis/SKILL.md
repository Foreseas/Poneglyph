---
name: harden-graphql-apis
description: "Keep a GraphQL API from being turned into a denial-of-service, password-guessing, cross-site request or data-leak tool, by bounding the work a client-written operation can cause before it runs (body and token caps at parse, static cost analysis with list-size multipliers from slicing arguments and coerced variables, alias, root-field, batch and depth limits, a hard cap on every first/limit argument), allowlisting trusted documents for first-party clients, charging each client's budget in GraphQL cost points instead of HTTP requests, counting per-attempt limits for login, OTP and coupon resolvers inside the resolver, refusing to execute operations from unpreflighted simple requests (GET without a custom header, form or multipart posts), masking errors and field suggestions, and authorizing in resolvers and data loaders; proven with nested-list, alias, variable, duplicate-field, batching and CSRF tests."
metadata:
  version: "1.0.1"
  tags: "graphql, graphql-api, graphql-security, graphql-server, graphql-dos, graphql-denial-of-service, denial-of-service, dos, resource-exhaustion, query-cost, query-cost-analysis, query-complexity, complexity-analysis, cost-analysis, static-cost-analysis, demand-control, cost-directive, listsize, slicing-arguments, depth-limit, query-depth, max-depth, nested-query, circular-query, cyclic-query, recursive-query, exponential-response, breadth-limit, aliases, alias-attack, alias-batching, graphql-cost-points, alias-overloading, batching-attack, query-batching, array-batching, batched-operations, alias-guessing, otp-guessing, 2fa-bypass, node-limit, shopify-query-cost, max-tokens, token-limit, parser-dos, directive-overloading, field-duplication, overlapping-fields, validation-dos, fragment-cycle, trusted-documents, persisted-queries, persisted-operations, operation-allowlist, query-allowlist, apq, introspection, disable-introspection, field-suggestions, did-you-mean, error-masking, graphql-csrf, csrf-prevention, xs-search, apollo-require-preflight, simple-request, preflight, graphql-get, graphql-upload, multipart-upload, resolver-authorization, dataloader, n-plus-one, graphql-armor, apollo-server, graphql-js, graphql-core, graphql-java, hasura, cve-2022-37734"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Apollo Server GraphQL API serves our web app and a partner integration. A pen test logged in by sending 1,000 aliased login mutations in one request, a nested friends query took the server down, the endpoint answers GET requests with cookies, and production still shows Did you mean suggestions. Our gateway only counts 100 HTTP requests per minute. Design the limits, the cost budgets, the CSRF handling and the tests."
  resources: "references/graphql-tables.md"
  status: "verified"
  verified-by: "compared both cost analysis papers, the Cost Directives draft, GitHub's and Shopify's limits, graphql.org's security page, Apollo Server's CSRF page, the graphql-java advisory with Checkmarx's analysis, GraphQL Armor's defaults and the November 2026 releases of graphql-js and graphql-core"
  sources-checked: "2026-12-25"
  not-checked: "the local measurements on graphql-core 3.3.0 and graphql-js 16.14.2 were not run again; the validation time of the patched versions was not measured"
---

# Harden GraphQL APIs

Use when building, reviewing or operating a GraphQL endpoint (Apollo Server,
GraphQL Yoga, graphql-js, graphql-core/Strawberry/Ariadne/Graphene,
graphql-java, Hot Chocolate, gqlgen, Hasura, a federation gateway), when a
pen test reports alias brute force, nested-query DoS, introspection or CSRF
on `/graphql`, when a public or partner GraphQL API needs fair rate limits,
or when a "depth limit 10" setting is being treated as the DoS fix. Inputs
are the schema (especially list fields and type cycles), which clients exist
(first-party only, partners, public), how requests arrive (POST JSON, GET,
multipart uploads, array batching, websockets), how authentication works
(cookies or bearer tokens), the existing gateway limits, and which resolvers
are expensive or security-sensitive (login, OTP, password reset, coupon
codes, search, exports). Produce per-request limits with numbers, a cost
model and where it runs, a rate-limit budget in points, the CSRF rule, error
and introspection policy, resolver-level authorization, and the attack tests.

## Knowledge that changes decisions

In a fixed-endpoint API the server decides how much work one request causes; in GraphQL the
client writes the program. One HTTP request can contain many operations
(array batching), each operation many root fields, each field repeated under
any number of aliases, and each list field nested inside another. Every
defense below is a way to compute or cap that work before execution, because
after execution starts the cost is already being paid.

Nested lists make response size exponential in query size. Wittern et al.
(ICSOC 2019) found exponential worst-case response size, `O(D^(n-1))` for a
list type cycle such as `User.friends: [User]`, in 14 of 16 commercial
schemas (87.5%), 38.3% of 8,399 GitHub schemas and 81.3% of the 1,739 larger
ones. Measured locally (graphql-core 3.3.0, Python 3.13): a 142-byte query
nesting `friends` 10 deep, where each resolver returns only 3 items, ran the
`friends` resolver 29,524 times and took 2.27 s; 8 deep was 3,280 calls.
Default validation accepted a 30-deep nesting with zero errors in both
graphql-core 3.3.0 and graphql-js 16.14.2. Nothing in the spec limits depth,
breadth, aliases or cost; every limit is something you add.

Depth limits do not bound cost. A depth-4 query `users(first:100) {
friends(first:100) { friends(first:100) { id } } }` is a legal 1,010,100-node
request under a depth limit of 5, and 100 sibling aliases at depth 2 cost as
much as 100 requests. Depth is a cheap sanity cap; the bound that matters is
static cost analysis: walk the operation once, multiply each list field by
the maximum it can return (the slicing argument such as `first`, or a
configured assumed size when there is no argument), and sum resolver weights.
Cha et al. (ESEC/FSE 2020) prove this linear-time analysis gives an upper
bound for resolve cost and response size and show on 10,000 GitHub and Yelp
queries that libraries that ignore pagination conventions both over- and
under-estimate. The GraphQL Cost Directives draft (IBM, 2021) standardizes
the schema side: `@cost(weight:)` and `@listSize(assumedSize:,
slicingArguments:, sizedFields:, requireOneSlicingArgument: true)`, with
`sizedFields: ["edges"]` for Relay connections and the rule that a static
estimate must never be lower than the dynamic cost. GitHub's public API is
the worked example: every connection must have `first` or `last` between 1
and 100, a call may touch at most 500,000 nodes, and rate limiting charges
points (requests needed per connection assuming every `first` is filled,
divided by 100, minimum 1; 5,000 points per hour per user) rather than
counting HTTP calls. See the [tables](references/graphql-tables.md).

The estimate is only as good as its inputs. A calculator that reads literal
arguments but not variables undercounts: in a local test the same operation
written with `first: $n` was estimated at 1,110 nodes by a literal-only
walker using a default of 10, while its real bound with `n = 1000` was
1,001,001,000. Run cost analysis after variable coercion, apply schema
default values for omitted slicing arguments, count fields under `@skip` and
`@include` as present unless the variables are already known, take the max
over the possible concrete types of an interface or union, and flatten
fragments. A cap also has to exist in the resolver itself: the schema type
`Int` accepted `first: 2000000000` with no validation error (only values
beyond 32 bits are rejected), so a resolver that trusts `first` will issue
that `LIMIT`.

Aliases turn one request into many attempts. In a local test one request
with 1,000 aliased `login(email, password)` mutations ran the resolver 1,000
times and found the right password in the last alias; a gateway limit of
"100 requests per minute" saw one request. The same works for OTP codes,
coupon codes and password-reset tokens, and with array batching
(`[{query}, {query}, ...]` in one POST, supported by several servers) or
many operations per document. Per-attempt limits for security-sensitive
actions belong inside the resolver or the service it calls, keyed by
account and by client, counting each invocation; an alias cap (GraphQL
Armor defaults to 15) and a batch cap are coarse backstops, not the control.

Parsing and validation are themselves attack surface, so cheap caps must
run before them. graphql-js and graphql-core both accept a token limit when
parsing (`max_tokens` in graphql-core; `maxTokens` in graphql-js, renamed
`maxLexicalTokens` in 17.1, 16.15 and 15.11, where the old name still works),
and both default to unlimited. Comments do not count towards the graphql-js
limit; the same releases add `maxComments` and `maxSourceLength` for them.
Validation's overlapping-fields rule was quadratic in conflicting fields at
one level: measured locally, 800 aliases `f: friends(first:i)` in a 23 KB
document took 3.12 s to validate in graphql-js 16.14.2 (0.81 s at 400,
0.19 s at 200) and 2.27 s in graphql-core 3.3.0, before any cost rule could
reject it. Update first: graphql-js 17.1.0, 16.15.0 and 15.11.0 and
graphql-core 3.3.2 and 3.2.14 (November 2026) give that rule a fixed work
budget; the graphql-core flaw is CVE-2026-75507.
graphql-java CVE-2022-37734 was a parser DoS through thousands of repeated
directives (`@aa @aa ...`): the token limit existed, but the parser read far
ahead before the limit was applied. Versions 17.4, 18.3 and 19.0 count tokens
before the ANTLR parser sees them and repair the grammar rule. Order the
pipeline: body-size cap, then token cap at parse, then cost, depth, alias
and batch rules, then the rest of validation and execution with a deadline.
Error lists are bounded by default in both libraries (100 errors plus one
"too many errors"), but custom rules and gateways often re-run validation.

Trusted documents beat every limit for first-party clients. If only your
own apps call the API, register each operation at build time under its
hash and execute only known hashes in production (graphql.org Security;
the legacy name is persisted queries). Then aliases, depth and introspection
are decided in code review. Automatic persisted queries (APQ), which let any
client register a new hash on first use, are a caching feature and give no
protection. Public and partner APIs cannot use an allowlist and need the
cost model.

Introspection and suggestions are discovery, not a boundary. Disabling
introspection with the standard rule still leaks the schema through
validation errors: with `NoSchemaIntrospectionCustomRule` enabled, `{ usr }`
returned "Cannot query field 'usr' on type 'Query'. Did you mean 'user' or
'users'?" in graphql-core 3.3.0. Mask suggestions and resolver exceptions in
production, but assume the schema is known and protect each field.

GraphQL CSRF hides in GET and multipart. A browser sends a "simple"
cross-site request without a preflight when it uses GET, or POST with
`text/plain`, `application/x-www-form-urlencoded` or `multipart/form-data`,
and it attaches cookies. If the server executes operations from such
requests, any site can trigger mutations as the logged-in user and time
queries for cross-site search (XS-Search). With CSRF prevention on (the
default since version 4, an option from 3.7), Apollo Server refuses to
execute unless `Content-Type` is something other than those three form types,
in practice `application/json`, or a non-empty `Apollo-Require-Preflight` or
`X-Apollo-Operation-Name` header is present. It never runs mutations over
GET, and `graphql-upload`'s multipart path needs that header too. Apollo
Server 2, which had `graphql-upload` on by default, was vulnerable; versions
2 and 3 no longer get fixes. The same rule applies to any
server: no operation from a request that could have been sent without a
preflight, and no mutations over GET.

Authorization still happens per object. A GraphQL query reaches the same
objects through many paths (`node(id:)`, nested fields, connections, batch
loaders), so checks belong in the resolver or the data loader that fetches
each object, not on the HTTP route or the root field only. The object-level
method is in enforce-object-level-authorization.

## Method

1. Inventory the surface. List transports (POST JSON, GET, multipart,
   array batching, websocket subscriptions), client classes (first-party,
   partner, public), every list field and every type cycle through a list,
   and the resolvers whose result an attacker wants to guess (login, OTP,
   reset token, invite code, coupon, gift card, existence checks).
2. First-party only: ship trusted documents. Extract operations at build
   time, store hash to document, execute only known hashes in production,
   reject free-text documents, and keep the cost and depth rules as defense
   in depth for internal tools. Do not count APQ as an allowlist.
3. Cap every list at the source. Every list field gets a required or
   defaulted slicing argument with a maximum (GitHub uses 1..100), enforced
   both in validation and in the resolver's database call, or a fixed
   assumed size. Unbounded `[Item]` fields without arguments are redesigned
   as connections (see paginate-with-keyset-cursors).
4. Build the cost model. Annotate weights (`@cost`, `@listSize` or the
   library's equivalent), default object fields to 1 and scalars to 0,
   compute cost after variable coercion with schema defaults, flatten
   fragments, take the max across abstract types, and reject operations over
   a per-request ceiling (GitHub: 500,000 nodes). Log estimated and actual
   cost per operation so the weights can be calibrated against real resolver
   time.
5. Add the coarse caps in parse order: request body size, the parser's token
   limit (start near a few thousand and measure your largest real operation),
   operations per document and per batch (1 unless batching is needed),
   aliases per operation, root fields, depth (a sanity value such as 10, a
   smaller limit on nested lists), and a fragment count. Fragment cycles are
   already rejected by the spec rule, so keep standard validation on.
6. Rate-limit in points. Charge each client the estimated cost before
   execution and refund the difference to the actual cost afterwards (Shopify
   reserves the requested cost, then refunds it; its documentation shows a
   2,000-point bucket refilled with 100 points per second, more on higher plans),
   with a bucket per user, per token and per IP, and keep a separate,
   smaller budget for mutations. Expose remaining points in headers or a
   `rateLimit` field so well-behaved clients can self-throttle. The bucket
   design itself is in design-rate-limits.
7. Put per-attempt limits inside sensitive resolvers. Login, OTP, reset and
   coupon resolvers count every invocation against the account and client
   key in shared storage, lock or slow down after N failures, and return a
   uniform result, regardless of how many aliases or batch entries carried
   them.
8. Close CSRF. Execute operations only from requests that required a
   preflight: `Content-Type: application/json`, or a required custom header
   on GET and multipart; never execute mutations over GET; set SameSite on
   session cookies; and restrict CORS origins when credentials are allowed.
9. Reduce discovery. Turn off introspection for public production unless the
   API is meant to be explored, mask field suggestions and internal error
   messages, and still treat the schema as public.
10. Authorize per object and field in resolvers and data loaders, including
    `node`/`nodes` and nested connections, and make batch loaders filter by
    the caller.
11. Bound execution. Set a per-operation deadline, cancel in-flight resolver
    work when it fires, cap concurrency per client, and use data loaders so
    a cost estimate in nodes roughly tracks database round trips.
12. Prove it with the [attack tests](references/graphql-tables.md): nested
    list cycle, 1,000-alias login, the same query with variables, a huge
    `first`, a 1,000-entry batch, 800 conflicting aliases at one level, a
    10,000-directive document, introspection plus misspelled-field
    suggestions, GET and `text/plain` and multipart requests with a cookie,
    and a cross-tenant `node(id:)`. Each must be rejected before resolvers run
    or limited to the configured count, with the decision logged.

## Boundaries and failure modes

Common failures: a depth limit as the only control; an alias limit as the
login brute-force fix; a gateway rate limit counting HTTP requests; a cost
calculator that ignores variables, defaults, fragments or abstract types;
slicing arguments capped in validation but not in the resolver; the token
limit left at its unlimited default while a cost rule runs after the
overlapping-fields check of an unpatched library; APQ mistaken for an allowlist; introspection off
but suggestions on; GET operations and `graphql-upload` multipart accepted
without a preflight header; and authorization on the root field only.

Static cost is an upper bound and can reject legitimate large queries.
Publish the limits and the cost of an operation, let clients page, and tune
weights from logged actual cost rather than raising the ceiling blindly.
Cost-based limits do not stop slow resolvers with constant cost (a regex,
an external call, a full-text search); give those explicit weights and
timeouts. Subscriptions need their own limits on connections, active
subscriptions and events per second; this skill covers queries and
mutations. Federation gateways should enforce limits at the gateway and each
subgraph should still cap its own lists. Password hashing, token
verification and SSRF in URL-taking resolvers are covered by
store-and-verify-passwords, verify-jwt-tokens and deliver-and-verify-webhooks.

Done when every list field has an enforced maximum, operations are rejected
above a published cost ceiling computed after variable coercion, the
parse-order caps are configured and measured against your largest real
operation, rate limits charge points, sensitive resolvers count each
attempt, simple-request execution is refused, suggestions are masked, and
the attack tests run in CI.

## Sources

- Wittern, Cha, Davis, Baudart, Mandel: "An Empirical Study of GraphQL
  Schemas", ICSOC 2019, arXiv:1907.13012 (worst-case response classes,
  Table 3).
- Cha, Wittern, Baudart, Davis, Mandel, Laredo: "A Principled Approach to
  GraphQL Query Cost Analysis", ESEC/FSE 2020, arXiv:2009.05632, and its
  artifact (10,000-query GitHub/Yelp corpus).
- IBM: "GraphQL Cost Directives" draft specification (2021), `@cost` and
  `@listSize`.
- GitHub Docs: "Rate limits and query limits for the GraphQL API" (points
  formula, 500,000-node limit, first/last 1..100, 10 s timeout); Shopify
  "GraphQL Admin API rate limits" (requested vs actual cost, refund) and
  Shopify Engineering "Rate Limiting GraphQL APIs by Calculating Query
  Complexity".
- graphql.org "Security" (trusted documents, depth, breadth and batch
  limiting, complexity analysis, introspection and error masking).
- Apollo Server docs: "Configuring CORS / Preventing CSRF" (csrfPrevention,
  simple requests, XS-Search, graphql-upload).
- GHSA-v62j-cxhh-fq22 / CVE-2022-37734 (graphql-java directive-overloading
  parser DoS) and Checkmarx's analysis.
- Release notes of graphql-js 17.1.0, 16.15.0 and 15.11.0 and of graphql-core
  3.3.2 and 3.2.14 (November 2026); GHSA-vj8h-fx38-h3vc / CVE-2026-75507
  (overlapping fields) and GHSA-r77w-qph3-7vf8 / CVE-2026-75508 (comments did
  not count towards `max_tokens`).
- GraphQL Armor (Escape) plugin docs for default alias and cost limits;
  Escape blog on alias and batching attacks.
- Local measurements, October 2026: graphql-core 3.3.0 (Python 3.13) and
  graphql-js 16.14.2 (Node 20): default depth acceptance, alias login
  brute force, nested-list resolver counts, overlapping-fields validation
  time, `max_tokens`/`maxTokens` rejection, error cap, suggestion leak with
  introspection disabled, 32-bit `Int` slicing values, literal-only vs
  variable-aware cost estimates.
- GitHub skill files reviewed as comparison (redhatproductsecurity
  prodsec-skills graphql-security, davila7 claude-code-templates
  graphql-security-specialist): both list depth limits, cost analysis and
  disabling introspection as checklist items; neither covers variable-aware
  cost, resolver-side caps, per-attempt limits inside resolvers, validation
  as a DoS stage, trusted documents versus APQ, suggestion leaks or CSRF via
  GET and multipart, and one places authorization outside resolvers.
