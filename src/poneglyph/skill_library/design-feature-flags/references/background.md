# Design feature flags: background

Longer explanation kept from the previous version of this skill (1.0.2). The SKILL.md rules take precedence where they differ.

Use when you need **runtime control** of behaviour without a redeploy: wrapping
a risky path so operators can disable it in seconds, classifying a new flag
(release vs experiment vs ops/kill vs permissioning), introducing a toggle
router that stays decoupled from call sites, making percentage targeting sticky
for users, hardening evaluation so a flag-service outage does not take down
requests, cleaning flag debt (owners, expiry, unique names), or reviewing code
that hard-codes flag strings deep in core logic, evaluates flags only by
calling a remote API on the hot path, or ships an untested “kill switch.”
Inputs are which behaviours must flip at runtime, who flips them (dev, PM,
ops), how long each flag should live, whether decisions are static per deploy
or per-request, PII available at the evaluation edge, and existing progressive-
delivery tooling. Produce: taxonomy + ownership, toggle-point / router
boundaries, kill-switch inverted default + fallback, local-eval / cache /
documented defaults, sticky hashing contract, lifecycle (name, owner, expiry,
removal), and a minimal test matrix—not canary stage math.

**Cross-skill ownership.** Canary sizes, concurrent baseline comparison,
promote / hold / rollback contracts, blast-radius arithmetic, and Kayenta-
style judgment are `stage-progressive-rollouts`. This skill owns **flag
machinery and taxonomy**: categories, router vs point decoupling, kill-switch
conventions, local evaluation and availability-over-consistency, sticky hash
for percentage *flags*, lifecycle/debt, and path testing without combinatorial
explosion. Automatic Closed/Open/Half-Open trip windows are
`design-circuit-breakers`; long-lived ops toggles are a *manual* circuit
breaker (Hodgson) and stay here. Per-client RPS admission is
`design-rate-limits`. Do not merge progressive-delivery contracts into this
skill.

## Knowledge that changes decisions

- **Four categories, two axes.** Release (short, mostly static), experiment
  (short–medium, highly dynamic / per user), ops / kill switch (seconds to
  flip; a few forever), permissioning (years, per request). Longevity ×
  dynamism drives router sophistication and how config is managed (Pete
  Hodgson / Martin Fowler Feature Toggles). Lab taxonomy table in references.
- **Decouple toggle point from toggle router.** Call sites ask a
  `FeatureDecisions` / injected config object (“include order cancellation?”),
  not a magic string like `isEnabled("next-gen-ecomm")` scattered through
  core. Invert control: inject the boolean/strategy so domain code does not
  depend on the flag SDK (Hodgson). Lab 10–12.
- **Kill switch = inverted flag + safe default + drilled fallback.** Name it
  `disable-recommendations` (or similar): flag **off** means feature **on**;
  enabling the flag turns the feature off. Cold-start / missing config must
  keep the safe default. Decide fallback (old path, static/cache, hide, queue)
  when you write the flag; rehearse the flip (Unleash kill-switch guidance;
  LaunchDarkly kill switches). Lab 3–5, 13.
- **Availability over consistency for evaluation.** SDKs evaluate from a
  local cache; background sync refreshes. If the control plane is down, serve
  last-known or documented defaults—**never** fail the user request because
  the flag service is unreachable (Unleash best practices §3; CAP preference
  for availability). Lab 6–8.
- **Sticky deterministic hashing for percentage flags.** Hash a stable unit
  id with a per-flag salt into 0..99 (or 0..100); enable when bucket <
  percentage. Same user always same side; raising % keeps prior users
  (Unleash / LaunchDarkly progressive targeting). Cohort *stage plans* and
  promote/hold still live in `stage-progressive-rollouts`. Lab 1–2, 14.
- **Short-lived by default; inventory has carrying cost.** Expire, owner,
  archive, remove dead paths. Never reuse a flag name/bit (Knight Capital /
  Hodgson caution). Kill switches and a few internal debug flags are the
  long-lived exceptions (Unleash §2). Lab lifecycle table.
- **Test three configs, not 2^N.** Production-intended on, fallback off, and
  all-on; most flags do not interact (Hodgson). Convention: off = legacy /
  safe path.
- **Server-side evaluation for PII.** Keep targeting context (email, user id)
  in your app; ship configuration to SDKs; avoid putting PII into the control
  plane or evaluating sensitive rules only in the browser (Unleash §6).
- **Not static config.** DB credentials, ports, CORS allowlists are
  configuration systems (long-lived, startup); flags are short-lived runtime
  control (Unleash §2 table). Lab 15.
- **Measured lab (Python, the author's own, files not included): ≥12 tests** —
  sticky buckets, inverted kill switch, service-down default, decision
  decoupling, missing-flag policy, percentage band, salt reshuffle.

## Method

1. Classify each flag: release / experiment / ops-kill / permissioning; set
   expected lifetime and who may flip it.
2. Name uniquely forever; never reuse. Kill switches use disable-/kill-
   prefixes that read clearly at 2am.
3. Place a thin toggle router (SDK + decisions object); keep toggle points at
   edges when UI/permissioning, deeper only for technical paths.
4. Inject decisions or strategies into domain code; ban raw flag-string checks
   in core modules.
5. For kill switches: invert logic, document default, implement and test
   fallback, bootstrap/cache so evaluation works offline.
6. For percentage targeting: sticky hash(unit_id, flag_salt) → bucket; unit
   at state boundary (session/tenant/flow). Hand stage sizes and promote/hold
   to `stage-progressive-rollouts`.
7. Evaluate locally; sync in background; document fail-open vs fail-closed
   default per flag (ops kill usually fail-open on the *feature*, i.e. keep
   serving until deliberately disabled).
8. Server-side eval when context is PII; frontend gets evaluated booleans
   only if needed.
9. Lifecycle: owner, description, expiry/review date, backlog removal task;
   time-bomb or flag-count cap if debt grows. Archive after code removal.
10. Test matrix: intended-on, fallback-off, all-on (+ kill-switch drill).
11. Expose live flag state to operators (metadata endpoint / admin).
12. Prove sticky hash, kill invert, and service-down behaviour in CI (this
    lab).

## Failure modes

- **Remote eval on every request** → flag outage becomes app outage (lab 6–7).
- **Non-inverted kill switch with default false** → cold start or bad cache
  silently disables the feature (lab 3–4).
- **Untested fallback** → “kill” returns 500s; worse than the original fault.
- **Magic-string sprawl in core** → cannot change scope without hunting every
  call site (lab 10–12).
- **Random per-request percentage** → flicker; breaks experiments and UX
  (lab 1).
- **Shared salt across unrelated flags** → correlated cohorts; changing salt
  mid-experiment invalidates results.
- **Flag name reuse** after removal → Knight Capital-class reactivation of
  dead code.
- **Flags as static config** → credentials/ports in the flag system; wrong
  consistency and lifetime model (lab 15).
- **Combinatorial test grid** for every flag combo → never finishes; miss the
  three that matter.
- **Client-side eval with PII rules** → leaks targeting data / keys.
- **No owner/expiry** → permanent inventory; cleanup deletes a real kill
  switch or leaves dead branches callable.

## Application rules

- Prefer **design-feature-flags** when the bug is *how flags are categorized,
  evaluated, defaulted, killed, or decoupled in code*.
- Prefer **stage-progressive-rollouts** when the bug is *canary sizing,
  baseline comparison, or promote/hold/rollback contracts*.
- Prefer **design-circuit-breakers** when the bug is *automatic trip on
  failure/slow-call rate*; use an ops toggle here when a *human* must degrade
  a non-vital path.
- Prefer **design-rate-limits** for per-client admission / shedding knobs that
  are not feature taxonomy.
- English identifiers and docs in repo skills; keep cross-links to sibling
  skill ids exact.

## References

Category matrix, kill-switch checklist, eval architecture, sticky hash sketch,
lifecycle, and “not a flag” table: `references/feature-flag-tables.md`.

## Sources

- Pete Hodgson / Martin Fowler: Feature Toggles (aka Feature Flags) —
  https://martinfowler.com/articles/feature-toggles.html
- Unleash: 11 best practices for building and scaling feature flag systems —
  https://docs.getunleash.io/guides/feature-flag-best-practices
- Unleash: How should I implement a kill switch for a critical production
  feature —
  https://www.getunleash.io/blog/how-should-i-implement-a-kill-switch-for-a-critical-production-feature
- LaunchDarkly: Kill switches, progressive rollouts, and user targeting —
  https://launchdarkly.com/blog/kill-switches-progressive-rollouts-user-targeting/
- Local measurements, October 2026: the author's Python lab (files
  not included)
