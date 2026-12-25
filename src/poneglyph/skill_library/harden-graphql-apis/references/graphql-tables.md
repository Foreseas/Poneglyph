# GraphQL hardening tables

Measured or quoted values behind the skill. Local numbers are from
graphql-core 3.3.0 on Python 3.13 and graphql-js 16.14.2 on Node 20
(October 2026), single run on a shared VM; treat times as orders of
magnitude, the growth rates and accept/reject results as the finding. Both
versions are outdated: graphql-core 3.3.2 / 3.2.14 and graphql-js 17.1.0 /
16.15.0 / 15.11.0 (November 2026) limit the work of the overlapping-fields
rule, so the validation times below apply to unpatched servers.

## Library defaults

| Check | graphql-core 3.3.0 | graphql-js 16.14.2 |
| --- | --- | --- |
| Depth 30 nested list, default validation | 0 errors | 0 errors |
| Parse token cap | `max_tokens=None` (unlimited); comments count only from 3.3.2 / 3.2.14 | `maxTokens` unset (unlimited); called `maxLexicalTokens` from 17.1, 16.15 and 15.11, with `maxComments` and `maxSourceLength` beside it, also unlimited |
| Token cap 1,000 on 5k-200k token doc | "Document contains more than 1000 tokens. Parsing aborted." | same (message reads "more that") |
| 200,000 repeated fields, parse only | 1.6 s | not measured |
| Validation errors for 5,000 unknown `@aa` | 101 (100 + "too many") | 101 |
| Fragment cycle `A -> B -> A` | rejected: "Cannot spread fragment 'A' within itself via 'B'." | spec rule, rejected |
| `first: 2000000000` on `Int` | accepted | accepted (Int is 32-bit) |
| `first: 3000000000` | rejected, non 32-bit Int | rejected |
| Introspection off (`NoSchemaIntrospectionCustomRule`), `{ usr }` | "Did you mean 'user' or 'users'?" | same rule set |

## Work amplification measured

| Input | Result |
| --- | --- |
| 1,000 aliased `login(email, password)` in one request | resolver ran 1,000 times; last alias succeeded |
| `friends` nested 4 / 8 / 10 deep, 3 items each | 40 / 3,280 / 29,524 resolver calls; 10 deep 2.27 s, query 142 bytes |
| 800 conflicting aliases `f: friends(first:i)` at one level, 23 KB | validation 3.12 s (js), 2.27 s (py); 400: 0.81 s / 0.61 s; 200: 0.19 s |
| 2,000 to 4,000 identical `name` fields | validation 0.38 to 0.42 s (py); identical fields merge cheaply |
| `users(first:100){friends(first:100){friends(first:100){id}}}` | 1,010,100 list nodes at depth 4 |
| Same with `first: $n`, literal-only estimator, default 10 | estimate 1,110; true bound at n=1000 is 1,001,001,000 |

## Published limits worth copying

| Provider | Rule |
| --- | --- |
| GitHub GraphQL | `first`/`last` required on every connection, 1..100; at most 500,000 nodes per call |
| GitHub GraphQL | points = requests needed per connection (assume every `first` filled) / 100, min 1; 5,000 points/h per user, 10,000 for Enterprise Cloud apps |
| GitHub GraphQL | secondary: 2,000 points/min on the GraphQL endpoint, 100 concurrent requests, 60 s CPU per 60 s for GraphQL; 10 s timeout and extra points charged after timeouts |
| Shopify Admin GraphQL | static requested cost reserved before execution, difference to actual cost refunded; the documentation's example shows a 2,000-point bucket restoring 100 points/s, depending on the plan (1,000 and 50 in the older Engineering blog post) |
| Shopify (all APIs) | input arrays max 250 items; pagination caps at 25,000 objects |
| GraphQL Armor defaults | max aliases 15, max cost 5,000 (object 2, scalar 1, depth factor 1.5) |

GitHub node counting example from its docs: `repositories(first:50)` with
`pullRequests(first:20){comments(first:10)}` and `issues(first:20){comments(first:10)}`
plus `followers(first:10)` is 50 + 1,000 + 10,000 + 1,000 + 10,000 + 10 =
22,060 nodes. Points example: 100 repos, 50 issues each, 60 labels each needs
1 + 100 + 5,000 = 5,101 requests, which is 51 points.

## Cost model inputs (Cost Directives draft)

| Construct | Default weight | Note |
| --- | --- | --- |
| Scalar or enum field, argument, input field | 0 | contained in its parent |
| Composite field or type | 1 | one resolver call |
| `@listSize(slicingArguments: ["first","last"], sizedFields: ["edges"])` | multiplier | Relay connection; largest slicing value wins if several are given |
| `@listSize(assumedSize: N)` | multiplier N | server must really return at most N |
| `requireOneSlicingArgument` | true | error if none or several slicing args present |
| Interface or union | max of member types | keeps static estimate an upper bound |
| Negative argument weights | allowed | field total is rounded up to 0 |

## Request pipeline order

| Stage | Cap | Why here |
| --- | --- | --- |
| HTTP | body size, batch length, CSRF header check, method (no mutations over GET) | before any GraphQL code |
| Parse | token limit, comment limit, directive count | parser DoS (CVE-2022-37734) |
| Pre-validation rules | aliases, root fields, depth, fragments, cost after variable coercion | before the quadratic overlapping-fields rule |
| Validation | spec rules with an error cap | fragment cycles, types |
| Execution | deadline, concurrency per client, data loaders, per-attempt limits in sensitive resolvers | cost the estimate cannot see |
| After | charge actual cost, log estimated vs actual | calibrate weights |

## CSRF request classes

| Request | Preflight? | Execute? |
| --- | --- | --- |
| POST `Content-Type: application/json` | yes | yes |
| POST `text/plain`, `application/x-www-form-urlencoded` | no | refuse |
| POST `multipart/form-data` (graphql-upload) | no | only with a required custom header |
| GET without custom header | no | refuse (XS-Search) |
| GET with `Apollo-Require-Preflight` or own header | yes | queries only, never mutations |

## Attack test suite

| Test | Pass condition |
| --- | --- |
| Nested list cycle 10+ deep | rejected by cost or depth before resolvers run |
| 1,000-alias login or OTP | at most the per-account attempt budget is consumed; rest refused |
| Same as array batch of 1,000 | batch cap or same per-attempt budget |
| Cost query rewritten with variables and omitted defaults | same estimate as the literal form |
| `first: 2000000000` | validation or resolver cap; database never sees it |
| 800 conflicting aliases at one level | rejected at token or alias cap, validation under 50 ms |
| 10,000 directives | rejected at parse |
| Introspection and misspelled field in production | no schema, no suggestion text |
| GET, `text/plain`, multipart with session cookie | 400, no resolver ran |
| `node(id:)` with another tenant's global ID | null plus uniform error |
