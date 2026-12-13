---
name: design-feature-flags
description: "Design feature flags and kill switches that stay safe when the flag service fails and do not rot: pick the category (release, experiment, ops, permission), decouple toggle points from the router, evaluate locally with safe in-code defaults, bucket users with stable salted hashes, and remove flags on a schedule. Use when adding a flag or kill switch, choosing a flag platform or OpenFeature, debugging users flipping between variants, or removing stale flags. Gives the traps models usually miss: the default that applies when the service is down, inverted kill-switch naming, one hash reused across flags correlating cohorts, unreleased features leaking through client-side flags, cached mobile flags that cannot kill instantly, and testing both paths without a combinatorial explosion."
metadata:
  version: "1.0.3"
  tags: "feature-flag, feature-flags, feature-toggle, feature-toggles, kill-switch, ops-toggle, release-toggle, experiment-toggle, permissioning-toggle, permission-toggle, toggle-router, toggle-point, sticky-hash, sticky-hashing, percentage-flag, flag-debt, flag-lifecycle, unleash, launchdarkly, fowler-feature-toggles, runtime-control, local-evaluation, availability-over-consistency, champagne-brunch, dark-launch-flag, openfeature, kill-switch, sticky-bucketing, flag-debt, client-side-flags"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Checkout recommendations sometimes melt the homepage under load; add a kill switch that defaults to recommendations ON, flips OFF when enabled, keeps serving if the flag service is unreachable, and uses a sticky hash for a staged percentage enable—without rewriting our canary promote/hold math."
  resources: "references/feature-flag-tables.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (Hodgson and Fowler toggle categories); OpenFeature and hashing practice from general knowledge, not re-read in this pass"
  not-checked: "vendor-specific SDK caching and streaming defaults"
---

# Design feature flags

Inputs: what the flag controls, its category and expected lifetime, who
flips it and how fast it must act, where it is evaluated (server, browser,
mobile), the flag platform, and the targeting needed. Output: flag spec
(key, category, owner, default, expiry), toggle point and router design,
evaluation and failure behaviour, bucketing, tests, removal plan.

## Decision rules

- Every flag has an owner, a category and an expiry date at creation. Release flags live weeks; experiments until a decision; ops kill switches may live long; permission flags are product config, not toggles.
- The in-code default is what runs when the flag service, network or SDK init fails. For kill switches choose the default that keeps the product working, and name the flag so "on" means the protective action (`disable_recommendations`), never a double negative.
- Evaluate locally from a cached ruleset streamed or polled from the service (availability over consistency); never make a blocking network call per evaluation on the request path.
- Decouple: code calls a toggle point with a semantic question (`can_show_new_checkout(user)`); the router maps that to flags and targeting. This keeps flag removal to one place. OpenFeature gives a vendor-neutral API for this.
- Percentage rollouts: bucket = hash(flag_key + salt + stable_user_id) mod 100,000. Reusing one hash without the flag key puts the same users in every early cohort and correlates experiments. Anonymous users need a stable id that survives login, or they flip variants.
- Client-side flags ship the ruleset or flag names to the browser or app: never put unreleased feature names, prices or targeting rules there; evaluate sensitive flags on the server.
- Mobile apps cache flags and may be offline: a kill switch needs a server-side enforcement path too, not only the app.
- Test both values of each flag that changes behaviour, plus the all-defaults and all-new combinations; not every combination. Fail CI on flags past expiry.
- Removal is part of the change: delete the flag, the losing path and its tests in one change once the flag is 100 percent or 0 percent for its stable period.

## Method

1. Write the flag spec; choose category and default from the failure case.
2. Place one toggle point per decision; route via the flag platform or OpenFeature provider.
3. Configure local evaluation, cache lifetime and the init-timeout behaviour.
4. Define bucketing and targeting; check flip-flopping with sample ids.
5. Tests for both paths; expiry lint in CI; removal ticket dated.

Tables for categories and lifecycle: [feature flag tables](references/feature-flag-tables.md).
Background: [background](references/background.md).

## Boundaries

Canary stages and promote or rollback contracts: progressive rollouts skill.
Automatic trip logic: circuit breakers skill. Done when the flag behaves
safely with the service down, cohorts are stable, and removal is scheduled.
