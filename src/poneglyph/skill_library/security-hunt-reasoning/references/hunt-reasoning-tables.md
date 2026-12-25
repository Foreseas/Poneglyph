# Hunt reasoning tables

## STRIDE: threat, violated property, where to look

| Threat | Violates | Typical tell in an app | Likely class |
|---|---|---|---|
| Spoofing | Authentication | stolen/forged token accepted, weak session binding | A07 Authentication Failures |
| Tampering | Integrity | client-supplied price/role/tenant trusted, unsigned data | A08 Integrity, API3 BOPLA |
| Repudiation | Accountability | security action not logged or logs editable | A09 Logging Failures |
| Information disclosure | Confidentiality | foreign record returned, stack trace, verbose error | A01, A10, CWE-200 |
| Denial of service | Availability | unbounded query/upload/regex, no rate limit | API4, CWE-770 |
| Elevation of privilege | Authorization | user reaches admin function or peer's object | A01, API1/API5, CWE-862 |

Source: OWASP Threat Modeling Cheat Sheet (STRIDE categories and properties).

## Picking the threat-modeling lens

| Scope | Lens |
|---|---|
| Technical design, components and flows | STRIDE over the DFD |
| One high-value attacker goal, multi-step | Attack tree |
| Abuse of a valid workflow or business rule | Misuse / abuse cases |
| Privacy harms | LINDDUN |
| Threats tied to business impact | PASTA |

## Base rates that set the starting priority

| List | Top items relevant to web/API hunting |
|---|---|
| OWASP Top 10 2025 | A01 Broken Access Control (100% of tested apps; SSRF folded in), A02 Misconfiguration, A03 Supply Chain, A05 Injection, A06 Insecure Design, A10 Exceptional Conditions (new) |
| OWASP API Top 10 2023 | API1 BOLA, API2 Broken Auth, API3 BOPLA, API4 Resource Consumption, API5 BFLA, API6 Sensitive Business Flows, API7 SSRF |
| CWE Top 25 2026 | 1 CWE-79 XSS, 2 CWE-78 OS Cmd (16 KEV, most), 3 CWE-89 SQLi, 4 CWE-306 Missing Authn, 5 CWE-284 Improper Access Control, 6 CWE-94 Code Injection, 10 CWE-862 Missing Authz, 13 CWE-918 SSRF, 22 CWE-863 Incorrect Authz; just outside: 26 CWE-639 IDOR, 44 CWE-352 CSRF |

Adjust for your surface: a managed-runtime web app has little CWE-787/416
memory-corruption exposure; a multi-tenant API lives on API1/CWE-639.

## Signal to confirmation: oracles

| Oracle | Observable | Confirms | Note |
|---|---|---|---|
| Direct reflection | result appears in response | injected logic executed | easiest; often absent |
| Boolean | true vs false condition changes response | injection reaches a condition | needs a stable baseline |
| Error | condition triggers DB/runtime error that changes response | injection evaluated | errors may be suppressed |
| Timing | true condition delays response | injection evaluated synchronously | repeat to beat jitter |
| Out-of-band | target makes DNS/HTTP callback you control | blind/async injection | most reliable when response is identical |
| Differential fingerprint | same probe, different output per engine | which interpreter/engine | e.g. `{{7*'7'}}` 49 Twig vs 7777777 Jinja2 |

Source: PortSwigger Blind SQL Injection and SSTI. Confirm with the least
proof that establishes impact, within scope, without destroying real data.

## Recurring class: hypothesis and the evidence that settles it

| Class | Hypothesis to state | Evidence that confirms | Evidence that kills it |
|---|---|---|---|
| IDOR / BOLA (API1, CWE-639) | object loaded by ID without owner/tenant scope | account B reads/changes A's object | uniform denial across two accounts |
| BFLA (API5) | admin function lacks role check | low role invokes it (any method) | denied for all methods |
| SSTI | user input rendered as template | math probe evaluated server-side | input rendered literally |
| SSRF (API7) | server fetches user URL unfiltered | callback / internal response reached | destination allowlisted |
| Race / TOCTOU | check and use not atomic | parallel requests overrun a limit | single-packet group stays within limit |
| Business logic | rule enforced only client-side or by step order | step skipped / value tampered accepted | server re-validates each step |
| Fail-open (A10) | error path skips the check | malformed input bypasses control | errors deny by default |

## Variant hunting after a fix

| Root-cause question | Where variants hide |
|---|---|
| Was the root cause fixed or just one path? | other call sites into the same sink |
| Same check on every entry? | sibling endpoints, batch, export, GraphQL, jobs |
| Fix covers all states? | race windows, partial construction, error paths |
| Regression test exists? | re-introduced by later refactor |

Source: Google Project Zero 2022 mid-year review (at least nine of 18
in-the-wild zero-days were variants of patched bugs).

## Durable generators behind named classes

| Generator | Shape | Classes it usually produces |
|---|---|---|
| Misplaced trust | a value the client controls is treated as a server fact | mass assignment / BOPLA, price or quantity tampering, tenant or user ID from a header or body |
| Confused identity | the principal that acts is not the principal that was checked | IDOR / BOLA, session fixation (pre-login identifier still valid after login), OAuth account linking at the relying party, jobs running as a service account |
| Unchecked state transition | a step, status or one-time action is not re-validated on the server | step skipping, replay of a one-time action, limit overrun under concurrency |
| Unsafe interpretation | data reaches a query, template, parser or renderer as code | SQL / command / code injection, SSTI, XSS, deserialization, XXE |
| Mismatched boundaries | two layers disagree about path, host, encoding, tenant or who enforces | path normalization gaps, host header and cache key confusion, request smuggling, a gate that protects only the HTML front door |

Source: Poneglyph hunt-reasoning and tech-vuln-mapping nodes (b283c50^).

## Hypothesis template

| Part | Question it answers | Example (multi-tenant invoice API you own) |
|---|---|---|
| Surface evidence | what was observed | `GET /api/invoices/:id` returns invoice JSON and a PDF link |
| Assumption | which rule may be missing, inconsistent or in the wrong layer | the loader fetches by ID without a tenant scope |
| Discriminating comparison | which one-variable change separates enforcement from failure | the same request by tenant B's test user for tenant A's test invoice, and for an absent ID |
| Control | what a correct rule produces | the same not-found response for foreign and absent IDs |
| Observable consequence | what would matter | tenant A's invoice data returned to tenant B |
| Impact path | which principal or boundary is affected | cross-tenant confidentiality (API1, CWE-639); the PDF link may be a second path |

A candidate whose comparison cannot run safely inside scope stays a note.

## Prioritization factors

| Raises priority | Lowers priority |
|---|---|
| high-value protected function: identity and recovery, payments and value movement, personal or regulated data, admin operations, file processing, cross-system integrations | assumptions with no observed support |
| boundary density: identity, tenant, service, parser and third-party transitions meet | duplicate of an observation already made |
| recent change or inherited code: new version, migration, acquired or legacy component | policy, rate or safety constraint on the needed comparison |
| behavior observed rather than inferred (routes, ownership model, state transitions) | only causally weak signals (status, reflection, banner) |
| a safe discriminating comparison exists | mature, consistently applied control (lowers the prior, never proves safety) |

Group hosts and routes into logical applications that share authentication,
routing and ownership; risk is correlated inside a group. Keep the factor
notes next to the rank so it can be challenged.

Source: Poneglyph hunt-reasoning and program-intel nodes (b283c50^).

## Signal strength

| Signal | Strength alone | What else produces it | What makes it decisive |
|---|---|---|---|
| Status code | weak | routing, gateway, soft-200 HTML shells for unknown routes | content type, body shape, and a one-variable differential |
| Reflected string | weak | echo without interpretation | evidence that the engine or browser interprets it in that context |
| Error or 500 | weak | type guard, parser, edge filter | exception class plus a boolean or timing pair with a baseline |
| Single timing difference | weak | jitter, cache, cold start | repetition against a measured baseline |
| Response size, hidden UI control, accepted syntax | weak | serialization, feature flags, client code | the protected data or state change itself |
| Own vs foreign vs absent object, same role and state | strong | ignored parameter if all three are identical | foreign data returned or foreign state changed |
| Before and after state of a tester-owned object | strong | eventual consistency, caches | re-read through an independent path |
| Role A vs role B, state A vs state B | strong | feature flags, abuse controls | only the decision input differs between the two requests |
| Out-of-band callback | strong for "the server fetched" | shared resolvers, prefetchers | impact needs reach into a protected internal service or credential |

## Recurring false leads

| Observation | Looks like | Often actually | Distinguishing control |
|---|---|---|---|
| 500 on a quote in a numeric parameter | SQL injection | number parsing failed before any query | exception class; boolean pair against a baseline |
| SQL-shaped variants in a search box return identical results | parameterized query | full-text tokenizer treated the input as words | the input never reached SQL; settle it in code or query logs |
| Mutated suffixes (`12abc`) return the same object | input filtering | leading-integer parsing | parser behavior in code or with a non-numeric prefix |
| Block on a cloud metadata address string | an SSRF filter at the fetcher | edge rule matching the string, even on routes that do not exist | a benign external URL shows whether a fetch happens at all |
| A callback arrives | SSRF impact | proof of a server-side fetch only | access to a protected internal service or credential |
| Value reflected safely in JSON | no XSS | a client may insert it into an unsafe DOM sink | trace the consumer, not the producer |
| Own, foreign and absent IDs give byte-identical responses | protected, or broken | parameter ignored or route anchored to the session (`users/current`) | an object reachable only through the ID |
| Gateway CSRF, companion-cookie or content-negotiation error | authorization denial | the prerequisite layer failed before the decision | a complete identity context for that action |
| Login-gated HTML page | backend protected | API, GraphQL and export routes run other middleware | each route family checked separately |
| CSP `connect-src` lists API, storage and payment hosts | a vulnerability | a map of trust relationships; weak CSP only raises the impact of a proven sink | a confirmed sink |
| Storage bucket answers access-denied | disclosure | proof the resource exists, nothing more | unauthenticated read or write is a separate claim |
| Unusual token length or alphabet | weak randomness | deviation from a platform default | many samples and knowledge of the generator |
| Version banner matches an advisory | vulnerable | inventory evidence | affected behavior deployed, reachable and uncontrolled |

Source: Poneglyph field-notes, access-control and toolbelt nodes (b283c50^).

## Business-logic invariants

| Dimension | Incomplete enforcement | Holding control |
|---|---|---|
| Who | transition allowed for the wrong role, tenant or owner | action, object and tenant decided together on every mutation |
| When | step N accepted without step N-1, or after the window | server-side state machine re-checks preconditions from trusted storage |
| How often | one-time action repeated or replayed | idempotent or single-use with atomic compare-and-set |
| What fields | price, role, discount or owner taken from the client | server-derived values; client copies are display hints |

A finding names the broken invariant, the sequence that breaks it under
valid authorization, and the concrete impact.

Source: Poneglyph business-logic node (b283c50^); OWASP WSTG Business Logic Testing.

## Coverage: proven negative versus block

| Outcome | Meaning | Closes the cell? | Recorded as |
|---|---|---|---|
| Proven negative | surface reached, comparison ran, rule held | yes, for the identities, states and variations used | covered, with those dimensions |
| Edge or rate block | transport fact about the edge at that moment | no | unreached; one entry, not one per surface |
| Identity or session gap | needs a second identity, another role, a registered device or another session type | no | unreached, with the missing input named |
| Tooling gap | needed capability absent | no | unreached, with the missing capability named |

Blocks leave offline work open: review of your own source, analysis of
traffic and client bundles already captured, and chain hypotheses built
from existing evidence. Edge, rate and registration controls are part of
the target's protection; working around them is not part of authorized
assessment.

Source: Poneglyph offensive-methodology and persistence nodes (b283c50^).

## Access vector and the two access conditions

| Record | Content |
|---|---|
| Knowledge | architecture, source, documentation, known risks available to the assessor |
| Identities | roles, privileges, seeded state |
| Position | network vantage, reachable components |
| Runtime evidence | logs, traces, data-flow information |
| Build mapping | which reviewed artifact matches which deployed build and configuration |
| Constraints | time, rate, safety and interaction limits |
| Discovery access | context that helped locate this finding |
| Exploit access | minimum context needed to exercise it |

Source: Poneglyph security-assessment-perspective node (b283c50^).

## Chains: one row per edge

| Field | Content |
|---|---|
| From primitive | acting principal, what it influences, boundary crossed, observed consequence |
| Precondition satisfied | the exact precondition of the next primitive this consequence meets |
| Evidence | the observation that shows the two connect (not a shared label or adjacent host) |
| Added value | what this hop adds to the claim; no added evidence, no hop |
| Stop condition | sufficient proof, scope doubt, unrelated data, risk of operational harm |

The composed claim is bounded by its weakest edge; report the control
responsible for each edge as well, since breaking one edge can leave the
primitives significant on their own.

Source: Poneglyph chaining and offensive-methodology nodes (b283c50^).

## Evidence gates for a reportable candidate

| Gate | Not enough on its own |
|---|---|
| Current authorization and scope for every destination, redirects included | a scope snapshot, valid credentials |
| Reproducible behavior | one observation |
| A control or differential that rules out expected behavior | an unusual response |
| Demonstrated security impact | status code, error, reflection, open port, weak header, version banner |
| Evidence captured by you with time, identity and request context | screenshots without context, tool output alone |
| Minimal, reversible proof with tester-owned identities and data | further escalation after the claim is proven |

Bearer-by-design capabilities (share links, expiring download links,
high-entropy guest-cart IDs) are findings only when discoverable, alive
past their lifecycle, or granting more than their purpose. Informational
behavior usually needs accepted, concrete impact. Drafts stay local until a
person reviews them.

Source: Poneglyph offensive-methodology, access-control and auto-accounts nodes (b283c50^).

## Reusing a public disclosure

| Keep | Drop |
|---|---|
| feature and preconditions | target names, endpoints, identifiers |
| boundary that failed (identity, ownership, parser, state, service) | payload text |
| smallest comparison that separated flaw from expected behavior | bounty amount as a severity measure |
| demonstrated impact and any evidenced chain | platform weakness label taken as an exact CWE |
| provenance, date, corroboration | frequency taken as current prevalence |

Source: Poneglyph hacktivity-intelligence node (b283c50^).
