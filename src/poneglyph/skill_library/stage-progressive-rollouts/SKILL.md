---
name: stage-progressive-rollouts
description: "Ship a risky code, config or feature change to production in stages: separate deploy from release, size canary cohorts, compare canary against a concurrent baseline on attributable metrics, and decide promote, hold or roll back from a contract written before traffic moves. Use when planning a canary or percentage rollout, choosing stage sizes and durations, writing automated rollback rules, or reviewing Argo Rollouts, Flagger or Kayenta analysis. Gives the rules models usually miss: compare against a baseline started at the same time (not the old fleet), metric windows no longer than the stage, the rule of three for rare failures, sticky cohorts, config and schema changes staged too, rollback that is tested."
metadata:
  version: "1.0.2"
  tags: "progressive-delivery, progressive-rollout, canary, canary-release, canary-analysis, staged-rollout, gradual-rollout, percentage-rollout, dark-launch, blue-green, rollback, promote, deploy-vs-release, cohort, stickiness, bucketing, blast-radius, error-budget, kayenta, safe-deploy, canary-baseline, promote-hold-rollback, argo-rollouts, flagger, kayenta, rule-of-three, baseline-comparison"
  requires: "code-reading, metrics-access"
  example-task: "We're about to ship a rewritten checkout pricing engine; plan a rollout that starts with a small slice of users, tells us automatically if it's worse than the old one, and lets us turn it off in seconds."
  resources: "references/rollout-math.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (canary arithmetic, rule of three, Google SRE canarying); Argo Rollouts and Flagger behaviour from general knowledge, not re-read in this pass"
  not-checked: "current Argo Rollouts and Flagger analysis field names"
---

# Stage progressive rollouts

Inputs: the change and what can go wrong, traffic volume and its daily
shape, SLIs available per version or cohort, how fast you can revert, and
whether the change touches data, config or other teams. Output: a written
rollout contract (stages, sizes, durations, metrics, thresholds, decision
owner), the mechanism, and a tested rollback.

## Decision rules

- Write the contract before traffic moves: per stage the cohort, size, minimum duration and request count, metrics with thresholds, and who decides. Unclear results mean hold, not promote.
- Compare canary with a baseline of the old version started at the same time and size, not with the existing fleet: long-running hosts differ in caches, memory and traffic mix.
- Split every metric by version or cohort; a 5 percent canary failing 20 percent of requests is only a 1 percent bump in fleet-wide dashboards.
- Size by detectability: to see a failure of rate p at all you need about 3/p requests in the canary (rule of three); a stage too small or short to see the defect is ceremony.
- Metric windows must be no longer than the stage (an errors-per-hour series judged over 30 minutes includes pre-canary data); exclude noise the change cannot cause; keep about a dozen user-facing SLIs.
- Cohorts are sticky (hash of user or account id with a per-rollout salt) so a user does not flip between versions; pipelines need whole work units in one arm.
- Include the slow signals: a stage covers at least one daily peak or batch cycle before 100 percent when the change affects them.
- Rollback must be one action, rehearsed in staging, and safe with data written by the new version (schema and payload stay backward compatible until the rollout ends).
- Config, feature-flag and schema changes are releases too: stage them the same way; a global config push is the most common unstaged outage.
- Argo Rollouts or Flagger: use analysis with a failure limit and an explicit inconclusive outcome that pauses; never let a missing metric count as success.

## Method

1. Define blast radius and revert time; pick stages (for example 1, 5, 25, 50, 100 percent) from the detectability math in [rollout math](references/rollout-math.md).
2. Choose metrics and thresholds per stage; check each is attributable to the change.
3. Wire the mechanism (traffic split, flag, cell or region waves) and the baseline.
4. Rehearse rollback; then run, recording each decision with evidence.
5. After 100 percent, remove the flag or old path on a dated plan.

Canary theory and metric selection: [background](references/background.md).

## Boundaries

Flag machinery and kill switches: feature flags skill. SLO alert rules:
SLO alerts skill. Cell and zone waves: shuffle sharding and cells skill.
Schema compatibility: live schema migration skill. Done when every stage
decision followed the contract with evidence and rollback was proven.
