# Feature-flag decision tables and counterexamples

Companion to `design-feature-flags`. Categories follow Pete Hodgson / Martin
Fowler Feature Toggles; availability and kill-switch conventions follow
Unleash and LaunchDarkly guidance. Progressive canary *stage math* stays in
`stage-progressive-rollouts`.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Taxonomy; toggle point vs router; kill-switch invert; local eval; sticky hash; flag debt | **this skill** |
| Canary sizes, concurrent baseline, promote/hold/rollback, blast radius | `stage-progressive-rollouts` |
| Automatic Closed/Open/Half-Open on error/slow rates | `design-circuit-breakers` |
| Per-dependency concurrency caps | `design-bulkheads` |
| Per-client RPS / admission | `design-rate-limits` |
| Retry timing for permitted calls | `design-backoff-and-timeouts` |

## Fowler categories (longevity × dynamism)

| Category | Longevity | Dynamism | Typical config | Notes |
| --- | --- | --- | --- | --- |
| Release toggle | Days–weeks | Mostly static per release | Source-controlled or env | Trunk-based; remove after GA |
| Experiment toggle | Hours–weeks | Per user / cohort | Fixed for experiment duration | Sticky assignment; do not retune mid-run |
| Ops toggle / kill switch | Short *or* indefinite | Runtime re-config in seconds | Distributed config + local cache | Manual circuit breaker for non-vital paths |
| Permissioning toggle | Months–years | Per request | Entitlement / segment rules | Champagne brunch = named cohort, not random canary |

## Kill-switch checklist

| Step | Requirement |
| --- | --- |
| Invert | Flag off ⇒ feature on; enabling flag disables feature |
| Name | `disable-…` / `kill-…` readable in an alert |
| Default | Documented safe default on cold start / missing flag |
| Fallback | Old path, static/cache, hide UI, or durable queue—chosen up front |
| Offline | Local cache / bootstrap; request succeeds if control plane is down |
| Drill | Flip in staging and low-traffic prod; confirm restore |
| Owner | Named owner + review date; exempt from “delete all stale release flags” sweeps |
| Scope | One concern per switch; avoid parent/child trees that obscure targeting |

## Evaluation architecture

| Mode | Behaviour | Use when |
| --- | --- | --- |
| Local cache + background sync | Eval is memory lookup; sync refreshes | Default for backend SDKs (availability > consistency) |
| Remote eval every request | Hard dependency on flag service | Avoid on user-facing hot path |
| Bootstrap file / object store | Seed cache before first sync | Restarts during control-plane outage |
| Server-side eval, client gets boolean | PII stays in app; frontend gets decision only | Browser/mobile with sensitive context |
| Documented default on miss | Open (legacy/safe) or closed per flag policy | Missing key, empty cache, unknown flag |

## Sticky hashing sketch

```
bucket = hash(stable_unit_id + ":" + flag_salt) % 100
enabled = bucket < rollout_percentage
```

| Property | Expectation |
| --- | --- |
| Stickiness | Same unit_id + salt ⇒ same bucket forever |
| Ramp | Raising percentage keeps prior enabled users, adds new |
| Salt change | Reshuffles everyone—avoid mid-experiment |
| Unit choice | Session / tenant / multi-step flow id at state boundary |
| Stage contracts | Sizes, metrics, promote/hold → `stage-progressive-rollouts` |

## Flag lifecycle

| Phase | Actions |
| --- | --- |
| Create | Unique name; category; owner; description; expiry/review; default |
| Ship | Toggle points via decisions object; tests for on/off/all-on |
| Operate | Expose live state; audit flips; kill-switch drills |
| Retire | Remove code paths; delete/archive flag; never reuse name |
| Debt control | Backlog removal task; time-bomb tests; optional flag-count cap |

## What NOT to put in flags

| Put in configuration / secrets | Put in feature flags |
| --- | --- |
| DB URLs, credentials, TLS material | A/B and multivariate experiments |
| Listen ports, CORS allowlists | Gradual behavioural rollout (with progressive skill) |
| API base URLs baked at deploy | Permission / beta / premium gates |
| Long-lived static tuning loaded at startup | Ops kill / degrade under load |

## Test matrix (avoid 2^N)

| Configuration | Purpose |
| --- | --- |
| Intended production (flags about to ship ON) | What you expect live |
| Fallback (those flags OFF) | Rollback / kill path |
| All ON | Catch latent interactions before a future release |
| Kill-switch drill | Fallback renders; restore works |

## Counterexamples

| Anti-pattern | What goes wrong | Fix |
| --- | --- | --- |
| `isEnabled("next-gen")` in every module | Scope change = repo-wide hunt | Decisions object / DI (lab 10–12) |
| Kill flag default false, non-inverted | Outage disables feature | Invert + safe default (lab 3–5) |
| Throw if flag service 5xx | Flag outage = app outage | Local cache + default (lab 6–8) |
| `random() < 0.1` per request | Flicker; broken experiments | Sticky hash (lab 1–2) |
| Reuse flag bit/name | Dead code reactivates (Knight Capital) | Unique names; delete paths |
| Credentials in flag payload | Wrong lifetime/consistency model | Real config/secrets system (lab 15) |
| Test every flag combination | Never done; false confidence | Three-config matrix |

## Primary sources

| Source | URL |
| --- | --- |
| Hodgson / Fowler Feature Toggles | https://martinfowler.com/articles/feature-toggles.html |
| Unleash 11 best practices | https://docs.getunleash.io/guides/feature-flag-best-practices |
| Unleash kill switch blog | https://www.getunleash.io/blog/how-should-i-implement-a-kill-switch-for-a-critical-production-feature |
| LaunchDarkly kill switches / rollouts / targeting | https://launchdarkly.com/blog/kill-switches-progressive-rollouts-user-targeting/ |
