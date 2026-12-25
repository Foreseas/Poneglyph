---
name: security-hunt-reasoning
description: "Decide where your own or an authorized application is most likely insecure and what to look at first: map the real attack surface and a product model (actors, objects, state transitions, who controls each value and who enforces each rule), weigh anonymous and highly privileged users, threat-model with the four threat-modeling questions and STRIDE, prioritize by likelihood times impact against OWASP Top 10 2025, OWASP API Top 10 2023 and CWE Top 25 base rates and by boundary density, recognize recurring classes (access control and IDOR/BOLA, injection and SSTI, SSRF, business-logic abuse, race conditions, fail-open error handling, supply chain), write testable hypotheses, tell strong differentials from weak signals and false leads, confirm with safe oracles, bound coverage and negative results, judge chains by their weakest link, and hunt variants of a just-patched bug. Background knowledge for systems you may test, not an attack playbook."
metadata:
  version: "1.1.2"
  tags: "security-hunting, security, appsec, vulnerability-hunting, bug-hunting, vulnerability-research, threat-modeling, threat-model, stride, dread, pasta, octave, linddun, vast, attack-trees, misuse-cases, abuse-cases, attack-surface, attack-surface-analysis, attack-surface-mapping, entry-points, trust-boundaries, data-flow-diagram, dfd, relative-attack-surface-quotient, rsq, owasp, owasp-top-10, owasp-top-10-2025, broken-access-control, a01, security-misconfiguration, a02, software-supply-chain, a03, cryptographic-failures, a04, injection, a05, insecure-design, a06, authentication-failures, a07, integrity-failures, a08, logging-failures, a09, mishandling-exceptional-conditions, a10, fail-open, failing-securely, cwe-636, owasp-api-security-top-10, api1, bola, idor, api3, bopla, api5, bfla, api6, sensitive-business-flow, api7, ssrf, cwe-top-25, cwe-79, xss, cross-site-scripting, cwe-89, sql-injection, cwe-352, csrf, cwe-862, missing-authorization, cwe-78, os-command-injection, cwe-94, code-injection, cwe-502, deserialization, cwe-918, cwe-639, cwe-284, cwe-863, server-side-template-injection, ssti, business-logic, logic-flaws, race-conditions, toctou, limit-overrun, single-packet-attack, blind-injection, boolean-oracle, timing-oracle, out-of-band, oast, variant-analysis, patch-gap, regression, project-zero, mitre-attack, reconnaissance, priority, likelihood-impact, risk-ranking, deny-by-default, least-privilege, defense-in-depth, scanner-blind-spots, defensive-security, authorized-testing, hypothesis-driven, product-model, trust-model, misplaced-trust, confused-identity, discriminating-comparison, differential-testing, weak-signals, false-positives, false-leads, evidence-quality, coverage, negative-results, proven-negative, blocked-surface, discovery-access, exploit-access, black-box, gray-box, white-box, vulnerability-chaining, exploit-chain, capability-composition, weakest-link, bug-bounty, hunt-strategy, program-scope, scope-enforcement, reportable-finding, disclosure-intelligence, hacktivity, technology-fingerprint, boundary-density, pentest-preparation"
  requires: "code-reading, system-architecture"
  example-task: "We own a multi-tenant SaaS (Next.js API, Postgres, background workers, S3, a third-party payments API) and want to find where it is most likely exploitable before our own pen test. Map the attack surface, threat-model it, decide which vulnerability classes to chase first and why, and describe how to go from a weak signal to a confirmed finding without guessing or breaking data, staying inside our own systems."
  resources: "references/hunt-reasoning-tables.md"
  status: "partial"
  basis: "compared on 2026-12-25 with OWASP Top 10 2025, OWASP API Security Top 10 2023, CWE Top 25 2026 with its key insights, the OWASP Threat Modeling and Attack Surface Analysis cheat sheets, OWASP WSTG business logic testing, PortSwigger Web Security Academy, the Project Zero 2022 mid-year review and MITRE ATT&CK Enterprise"
  not-checked: "everything marked as Poneglyph nodes (generators, six-part hypothesis, signal strength, false leads, coverage cells, chains, evidence gates) is own methodology without an outside source; probes were not executed"
---

# Reason about where your app is weak and what to hunt first

Use when you are responsible for finding security weaknesses in software you
own or are explicitly authorized to test: before a pen test or bug-bounty
submission against your own target, when a new feature, integration, role or
data flow lands, when deciding where limited review time goes, when a report
or scanner result needs triage, or when a single fix needs variant hunting
so the class is closed and not just the one path. Inputs are the system's
real entry and exit points, the data it holds, the identities and roles, the
trust boundaries, and the technology in use. Output is a ranked picture of
likely weakness and a plan to confirm or dismiss each candidate from
evidence. This is background knowledge and a way of thinking, not a list of
commands and not guidance for attacking systems you do not control.

## Knowledge that changes decisions

Hunting is not scanning. A scanner enumerates known signatures; hunting
starts from a model of the system and asks where the design, not just the
code, lets an attacker reach data or actions they should not. The two feed
each other, but the high-impact classes (authorization, business logic,
multi-step state) are exactly the ones automated tools miss because they
have no model of intended behavior (OWASP Business Logic Testing).

Named classes are a recall aid, not the model. Underneath most findings
sit a few durable generators: misplaced trust (a value the client controls
is treated as a server fact), confused identity (the principal that acts is
not the one that was checked), unchecked state transitions (a step, status
or one-time action is not re-validated on the server), unsafe
interpretation (data reaches a query, template, parser or renderer as
code), and mismatched boundaries (two layers disagree about path, host,
encoding or tenant, or about which of them enforces the rule). A product
model lists actors, identities, objects, privileged actions, data flows,
state transitions and integrations, and for every security-relevant value
records which component controls it and which component is responsible
for enforcing the decision built on it. Routes, client bundles, error
messages, documentation and old reports are partial observations of that
model; their value is the assumption they reveal, not a request to replay.

Attack surface is the frame. OWASP defines it as the sum of all paths for
data and commands into and out of the application, plus the code that
protects those paths (connection, authentication, authorization, logging,
validation, encoding), plus the valuable data (secrets, keys, PII, business
data), plus the code that protects that data. You overlay the user types,
and the two extremes carry most of the risk: the anonymous/unauthenticated
caller and the highly privileged admin. High-risk regions are the
remote- and internet-facing entry points, especially where anonymous access
is allowed; backward-compatible and custom interfaces; and the security code
itself (crypto, auth, access control, session). Dead features, old versions,
extra API endpoints and backups all enlarge the surface without adding value
(OWASP Attack Surface Analysis). A change to the surface is the trigger to
re-model: new entry point, new role, new trust boundary, new integration.

Threat modeling turns the surface into specific threats. The Threat Modeling
Manifesto's four questions drive it: what are we working on, what can go
wrong, what are we going to do about it, did we do a good enough job. Model
the system (a data-flow diagram showing processes, stores, flows, external
entities and trust boundaries), then walk STRIDE over each element so every
threat maps to the security property it violates: Spoofing/authentication,
Tampering/integrity, Repudiation/accountability, Information
disclosure/confidentiality, Denial of service/availability, Elevation of
privilege/authorization (OWASP Threat Modeling Cheat Sheet). STRIDE is the
default for a technical design; attack trees fit a single high-value
attacker goal, misuse/abuse cases fit abuse of a valid workflow, LINDDUN
fits privacy, PASTA ties threats to business impact. Pick the lens that fits
the scope rather than running all of them for show.

Prioritize by likelihood times impact, anchored to base rates, not vibes.
The current evidence on what actually breaks:

- OWASP Top 10 2025 keeps A01 Broken Access Control at number one; its contributed data
  found some form of broken access control in 100% of applications
  tested. SSRF now sits inside A01. New for 2025 is A10
  Mishandling of Exceptional Conditions (improper error handling, logic
  errors and failing open, CWE-636), and A03 Software Supply Chain Failures
  rose to third. Injection is A05, Insecure Design A06.
- OWASP API Security Top 10 2023 puts object-level authorization (API1 BOLA)
  first, with object-property-level (API3 BOPLA: mass assignment plus
  excessive data exposure), function-level (API5 BFLA), unrestricted access
  to sensitive business flows (API6) and SSRF (API7) close behind. APIs
  expose far more object identifiers than classic web apps, so authorization
  is the dominant API risk.
- CWE Top 25 2026 (from 81,550 CVEs; its new formula adds known
  exploitation, KEV, and exploit prediction, EPSS) ranks CWE-79 XSS first
  (score 44.24), CWE-78 OS command injection second (44.19, with 16 the most
  KEV CVEs) and CWE-89 SQL injection third, then CWE-306 Missing
  Authentication (up 17 places), CWE-284 Improper Access Control (up 14) and
  CWE-94 code injection. CWE-862 Missing Authorization is tenth, CWE-918
  SSRF 13th. CWE-639 (authorization bypass through user-controlled key, the
  IDOR CWE) sits just outside at 26, and CWE-352 CSRF fell from 3 to 44.
  Formula and dataset changed, so a lower rank than in 2025 does not prove
  that a class became rarer.

The signal from all three: access control and injection dominate, logic and
design flaws are high-impact and under-detected, and actively-exploited-in-
the-wild weight (KEV) is where command/code execution and missing
authentication live. That ordering
is a starting prior; adjust it for your own surface (an app with no native
rendering has little buffer-overflow exposure; a multi-tenant API lives or
dies on BOLA).

Base rates set the prior; your system sets the order. Priority rises with
the value of the protected function (identity and account recovery,
payments and value movement, personal or regulated data, administrative
operations, file processing, cross-system integrations), with boundary
density (places where identity, tenant, service, parser and third-party
trust transitions meet), with recent change or inherited code (new
versions, migrations, acquired or legacy components), with how much of the
relevant behavior is observed rather than inferred, and with whether a
safe discriminating comparison exists. It falls with unsupported
assumptions, duplicated observations, policy or safety constraints and
causally weak signals. Mature controls lower the prior for common failures
without proving safety. Hosts and routes grouped into logical applications
that share authentication, routing and ownership predict correlated risk
better than a hostname count. A rank with its factors written next to it
can be challenged; a single score hides subjective inputs.

Every input has a ceiling. Public disclosures (bug-bounty write-ups,
advisories) are a biased sample: they suggest mechanisms worth checking on
a similar feature but prove nothing about another implementation, and a
class reported often may be persistently weak or already picked over. The
reusable part of a disclosure is the feature and its preconditions, the
boundary that failed, the smallest comparison that separated flaw from
expected behavior, and the demonstrated impact; payload text and
target-specific identifiers are not durable. A technology fingerprint or
version string is inventory evidence: even a correct advisory match does
not show that the affected behavior is deployed, reachable and
uncontrolled, a known-exploited listing adds urgency rather than
applicability, and a missing fingerprint excludes nothing. Reconnaissance
describes surface, not importance. Several tools reporting the same
observation are one piece of evidence, not several.

Recurring classes worth internalizing, each with its tell:

- Broken access control / IDOR / BOLA: a correct login check followed by a
  lookup that trusts an ID from the request. Split into vertical (reaching a
  higher role's function) and horizontal (reaching a peer's resource); both
  are tested by holding two accounts and swapping identity (PortSwigger
  Access Control; WSTG Authorization). Obscurity (random IDs, hidden URLs,
  client-side or Referer checks, GUI-only hiding) is not a control.
- Injection (SQL, OS command, code, template): untrusted input crossing into
  an interpreter. Server-side template injection shows up when a math probe
  is evaluated server-side (for example `{{7*7}}` rendering `49`), and the
  engine fingerprints itself through differential payloads (`{{7*'7'}}` is
  `49` in Twig but `7777777` in Jinja2) (PortSwigger SSTI).
- SSRF: the server fetches a user-controlled URL; the win is reaching
  internal metadata or services past the firewall.
- Insecure design and business-logic abuse: the feature works as coded but
  the rules can be subverted (price tampering, step-skipping, replaying a
  one-time action, negative quantities). No scanner understands the intended
  workflow, so this is human-only reasoning (OWASP Business Logic Testing).
  The useful frame is the invariant the product depends on (money,
  inventory, privilege, uniqueness) and the four ways its enforcement goes
  incomplete: who may make the transition, when it is valid, how often it
  may run, and which fields may change. A multi-step flow (preview,
  confirm, pay) is a real state machine only when server-side state binds
  the steps; steps that trust client fields re-sent at each request allow
  skipping and value substitution.
- Race conditions / TOCTOU: a security check and the use of its result are
  separated by a window. Limit-overrun (redeeming a code, gift card or
  balance twice) and hidden sub-states (a logged-in-but-pre-MFA window,
  partial object construction) are the common shapes; the single-packet
  attack collapses network jitter so the window is reachable (PortSwigger
  Race Conditions, Black Hat USA 2023).
- Mishandling of exceptional conditions: the error path fails open, leaks
  stack traces, or skips the check it was supposed to enforce (OWASP Top 10
  2025 A10).

A hypothesis worth time has six parts: the surface evidence (an observed
feature, route, field, state or component), the assumption that may be
broken (a rule missing, inconsistent, or enforced in the wrong layer), a
discriminating comparison able to separate enforcement from failure, the
control (what a correct rule produces under that comparison), the
observable consequence that would matter (data, state or behavior), and
the impact path (which principal or boundary is affected). Writing it this
way keeps evidence apart from interpretation and exposes the alternative
explanations. A hypothesis whose comparison cannot be run safely inside
the authorized scope ranks lower however attractive its impact.

From signal to confirmation, use an oracle, not a guess. Even when the
response hides the result, you can confirm a vulnerability through a side
channel: a boolean oracle (a true/false condition changes the response), an
error oracle (a condition triggers a database error that changes behavior),
a timing oracle (a true condition sleeps), or an out-of-band oracle (the
target makes a DNS/HTTP callback you observe) (PortSwigger Blind SQL
Injection). A confirmed finding is one reproduced through an oracle with a
minimal proof, not an anomaly you eyeballed once.

Signals differ in strength. A status code, a reflected string, an error
page, a response size or a single timing difference is weak on its own,
because a gateway, edge filter, type parser, cache, feature flag or abuse
control can produce it before the application decision runs. Differentials
that change one input at a time are strong: the same request as the owner,
as a second controlled identity and with an absent ID; before and after
state of a tester-owned object; one role against another; one workflow
state against another. Recurring false leads: a numeric parser that fails
with a 500 on a quote before any query runs looks like SQL injection; a
full-text search that treats SQL-shaped input as search terms returns
identical boolean variants because the input never reached SQL, not
because a parameterized query handled it; a leading-integer parser that
ignores a suffix looks like filtering; an edge rule that reacts to a cloud
metadata address string even on a route that does not exist looks like
SSRF filtering, while only a benign external fetch control shows actual
retrieval; JSON that reflects a value safely may still feed a client that
inserts it into an unsafe DOM sink, which puts the flaw in the consumer;
byte-identical responses for own, foreign and absent IDs mean the
parameter is ignored or the route is anchored to the session, not that
cross-user access works; a gateway CSRF or content-negotiation error
describes the layer in front of the authorization check, not its verdict.
A login-gated HTML page says nothing about the API, GraphQL or export
route behind it, which often run different middleware. The tables in
[hunt-reasoning-tables](references/hunt-reasoning-tables.md) collect these
distinctions together with the hypothesis template, prioritization factors
and evidence gates.

Hunt variants, not just the one path. Project Zero's 2022 mid-year review
found that of 18 in-the-wild zero-days, at least nine were variants of
previously patched bugs and four were variants of 2021 in-the-wild
zero-days, because the original fix addressed one execution path while the
root cause survived. The decision this drives: when a bug is found or
patched, enumerate the other call sites, inputs and states that reach the
same root cause, and treat a one-path patch as incomplete until the class is
closed.

Coverage and negative results are statements about cells: asset, endpoint
family, input surface, method, identity, state, variation family and
observed result. Request counts measure activity, repeating equivalent
requests adds nothing, and one failed probe does not make a surface safe.
A proven negative (the surface was reached, the comparison ran, the rule
held) closes its cell. A block (an edge challenge, a rate limit, a missing
second identity, a session type that does not cover a separate mobile API)
closes nothing: the cell is unreached, not secure, and static review of
your own code or of traffic already captured still continues. Anonymous or
single-role observations cannot settle authenticated or cross-role rules,
and a result from two identities does not generalize to every role,
tenant, state or transport. A defensible conclusion names the identities,
states, surfaces and controls covered and lists unreachable boundaries and
unresolved alternative explanations as part of the result.

Perspective is a test condition. What the assessor holds (source,
architecture, accounts and roles, network position, logs and traces)
decides which states are reachable and which behavior is interpretable.
Every finding has a discovery access, the context that helped find it, and
an exploit access, the minimum context an attacker needs to use it. A flaw
found by reading source may still be reachable anonymously from the
internet; one found with an admin account may need that admin. Collapsing
the two understates or overstates risk. External-only results measure what
is discoverable from outside; source-informed results reach more branches
but may describe code that is dead, absent from the deployed build or
neutralized by configuration, so a code-level suspicion is settled against
the deployed system and an externally seen behavior is traced back to the
component that enforces it.

Chains are causal claims. Weaknesses gain severity through adjacency: a
disclosure exposes a credential that crosses an identity boundary, a
server-side fetch reaches an internal service, a client-side sink acts
inside a privileged session. Each primitive is described by its acting
principal, what it can influence, the boundary it crosses, its
preconditions and its observed consequence, and an edge exists only where
an observed consequence demonstrably satisfies the next precondition;
shared labels or adjacent infrastructure are not edges. The composed claim
is as strong as its weakest edge, every edge needs its own evidence and
authorization, and a step whose boundary, precondition and added evidence
are not clear in advance is not worth its risk. When the next hop would be
unsafe or out of scope, the confirmed capability is the result and the
rest stays a hypothesis; breaking one edge can still leave the individual
primitives significant.

Authorization is a precondition, not a memory. On a third-party program it
is the current policy: eligible assets, exclusions, permitted test
classes, rate and account limits. A request is in scope only if every
destination it reaches, redirects included, is in scope; an old scope
snapshot explains past decisions while the current policy governs later
ones; holding valid credentials grants an identity, not scope. Scope
enforced in the tooling before a request leaves is more reliable than
scope remembered. Human checks, registration controls and rate or abuse
controls are part of the target's protection, not obstacles. A reportable
candidate is in scope, reproducible, separated from expected behavior by a
control or differential, shows security impact rather than an unusual
response, rests on evidence you captured yourself with time, identity and
request context, and stops at a minimal, reversible proof using
tester-owned identities and data. Bearer-by-design capabilities (share
links, expiring download links, high-entropy guest-cart IDs) are meant to
work for whoever holds them; they become a finding only when discoverable,
alive past their lifecycle, or granting more than their purpose.
Informational behavior (an open redirect, a missing header, a rate-limit
observation) usually needs accepted, concrete impact to count. A draft
report stays a local evidence summary until a person has reviewed it;
automatic submission does not fit uncertain scope and unfinished
validation.

MITRE ATT&CK is the complementary frame for "what would an adversary do with
a foothold": a knowledge base of adversary tactics (the why) and techniques
(the how), 15 enterprise tactics from Reconnaissance (TA0043) through
Initial Access, Privilege Escalation and Exfiltration to Impact. It is for
reasoning about post-access movement and detection coverage, not for finding
the application vulnerability itself; keep it distinct from the app-vuln
classes above.

## How to reason through a hunt

1. Map the surface. Enumerate every entry and exit point (UI forms, HTTP
   headers and cookies, APIs, files, databases, other storage, messages and
   email, runtime args, background jobs, storage URLs), the data each
   touches, and where it is stored. Bucket them by type and risk, then focus
   on the remote, anonymous and privileged ones. Note what is dead or
   duplicated: it is surface without value.
2. Overlay identities and trust boundaries. For each user type, especially
   anonymous and admin, mark which functions and data it should and should
   not reach, and every point where a less-trusted zone's data crosses into
   a more-trusted one.
3. Model threats. Draw the data flow, run STRIDE over each element, and for
   high-value goals or workflow abuse add attack trees or misuse cases.
   Write each threat as "an actor does X to Y, violating property Z".
4. Prioritize. Score likelihood times impact, anchored to the Top 10 / API
   Top 10 / CWE Top 25 base rates and adjusted for your surface. Spend the
   next hour on the highest-ranked candidates, not on whatever a scanner
   flagged.
5. Form hypotheses per class. Each ranked candidate gets its surface
   evidence, the assumption that may be broken ("object loaded by ID
   without a tenant scope", "template renders user input", "check and use
   are not atomic"), the discriminating comparison with its control, the
   consequence that would matter and the impact path. A candidate without
   a safe comparison stays a note, not a test.
6. Confirm from signal to finding through a one-variable differential or
   an oracle (boolean, error, timing, out-of-band) with an established
   baseline, reproduce it with a minimal case, and stop at the least proof
   that establishes impact. Stay within scope and avoid actions that
   destroy or exfiltrate real data. Discovery access and exploit access
   are recorded separately.
7. Hunt variants. For every confirmed or patched issue, list the other paths
   and states that hit the same root cause and check them before declaring
   the class closed.
8. Record coverage as cells (surface, identity, state, variation, result).
   Blocked cells are unreached, not safe; a chain is a separate hypothesis
   whose every edge needs its own evidence.
9. Re-model on change. A new entry point, role, boundary or integration
   resets the surface; re-run from step 1 for the delta.

## Boundaries and failure modes

- Treating a scanner run as the hunt: the highest-impact classes (authz,
  logic, multi-step state) are precisely what signature tools miss.
- Starting from payloads instead of a model: you test what you know how to
  type, not where the system is actually exposed.
- Ranking by novelty or ease instead of likelihood times impact against real
  base rates; the boring BOLA is more likely than the exotic memory bug in a
  managed-runtime web app.
- Calling an anomaly a finding without an oracle and a minimal repro, or
  reading a status code, error, reflection or single timing blip as proof
  when a gateway, parser or edge filter could have produced it.
- Treating a block (edge challenge, rate limit, missing identity) as a
  negative result, or a two-identity result as a complete policy model.
- Counting overlapping tools as independent confirmation, or a fingerprint
  or version match as a finding.
- Inflating a chain past its weakest evidenced edge, or merging discovery
  access and exploit access into one severity.
- Patching or celebrating one path and leaving the root cause open for a
  variant (the Project Zero lesson).
- Trusting obscurity (random IDs, hidden endpoints, client-side checks) as
  if it were access control.
- Ignoring the error and exception paths, where fail-open and leakage live
  (A10 2025).
- Forgetting that attack surface drifts: dead features, old API versions and
  backups keep exposure alive after the feature is gone.
- Confusing ATT&CK tactics (adversary behavior with a foothold) with
  application vulnerability classes (how the foothold is gained).
- Doing any of this against a system you are not authorized to test; this
  knowledge is for your own or sanctioned targets only.
- This skill is the reasoning and prioritization layer. Source-to-sink
  review of your own code with failing tests is in
  review-code-for-security-flaws, and deciding and enforcing object access
  is in enforce-object-level-authorization.

## Sources

- OWASP Threat Modeling Cheat Sheet (four questions, DFDs and trust
  boundaries, STRIDE categories and violated properties, technique-selection
  table: attack trees, misuse/abuse cases, LINDDUN, PASTA, OCTAVE, VAST;
  mitigate/eliminate/transfer/accept; review questions).
- OWASP Attack Surface Analysis Cheat Sheet (definition as paths in/out plus
  protecting code plus valuable data plus its protecting code; entry/exit
  point and interface-type lists; focus on remote and anonymous points;
  dead features/old versions/backups as surface; Relative Attack Surface
  Quotient, Howard/Pincus/Wing "Measuring Relative Attack Surfaces").
- OWASP Top 10 2025 (A01 Broken Access Control at number one with SSRF folded
  in; A03 Software Supply Chain Failures; A05 Injection; A06 Insecure
  Design; A10 Mishandling of Exceptional Conditions, new, CWE-636 failing
  open).
- OWASP API Security Top 10 2023 (API1 BOLA, API3 BOPLA, API5 BFLA, API6
  unrestricted access to sensitive business flows, API7 SSRF).
- CWE Top 25 2026 and its key insights (CWE-79 first at 44.24; CWE-78 second
  with the highest KEV count, 16; CWE-306 up 17 to fourth; CWE-862 tenth;
  CWE-639 at 26 and CWE-352 at 44 outside the list; dataset of 81,550 CVEs;
  new scoring formula).
- OWASP WSTG Business Logic Testing (scanners cannot find logic flaws;
  think beyond conventional wisdom; price/workflow/loyalty abuse examples)
  and Authorization Testing / PortSwigger Web Security Academy Access Control
  (vertical vs horizontal, two-account testing, never rely on obscurity,
  deny by default, method-based bypass).
- PortSwigger Web Security Academy: Server-Side Template Injection (fuzz and
  `{{7*7}}` / `{{7*'7'}}` differential fingerprinting), Blind SQL Injection
  (boolean, error, timing and out-of-band/DNS oracles), Race Conditions
  (TOCTOU, limit overrun, hidden sub-states, partial construction,
  single-packet attack, Black Hat USA 2023 "Smashing the state machine").
- Google Project Zero, "2022 0-day In-the-Wild Exploitation...so far" (June
  2022): 18 in-the-wild zero-days, at least nine variants of previously
  patched bugs, four variants of 2021 in-the-wild zero-days; root cause
  outliving a single-path patch.
- MITRE ATT&CK Enterprise (tactics = adversary goal/why; 15 tactics from
  Reconnaissance TA0043 to Impact; used for post-access reasoning, not app
  vuln discovery).
- Poneglyph knowledge nodes removed in commit b283c50 (recovered from
  b283c50^, src/poneglyph/knowledge/security/): hunt-reasoning (durable
  vulnerability generators, product model, six-part hypothesis, weak
  versus differential signals, prioritization factors, bounded negatives),
  offensive-methodology (scope as runtime precondition including
  redirects, evidence gates, coverage cells, chaining, no automatic
  submission), access-control and auto-accounts (one-variable comparisons
  across own, foreign and absent objects; bearer-by-design capabilities),
  field-notes (recurring false leads), chaining, program-intel,
  hacktivity-intelligence, tech-vuln-mapping, business-logic,
  security-assessment-perspective, persistence (proven negative versus
  block).
