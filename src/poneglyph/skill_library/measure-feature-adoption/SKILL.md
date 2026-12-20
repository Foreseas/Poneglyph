---
name: measure-feature-adoption
description: "use this when a product team wants to know whether people use a feature: defining adoption, activation and retention metrics, an event tracking plan with names and properties, funnels and cohorts, and interpreting the numbers with care. Not for split-test statistics or web search analytics."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "data, product-analytics, feature-adoption, tracking-plan, funnel, retention"
  example-task: "Define metrics and a tracking plan to see whether the new export feature is used."
---
# Measure feature adoption

## When to use / not
- Use for usage measurement inside a product.
- Not for evaluating experiments (see analyze-split-test-results).

## Steps
1. **Question first**: what decision depends on the answer (keep, improve, remove, promote)?
2. **Define metrics with explicit denominators and observation windows**:
   - Eligible users (have access/entitlement) vs actual viewers (saw the entry point) — keep these separate so discoverability is measurable.
   - Adoption rate = users who used the feature at least once ÷ clearly stated denominator (eligible or viewers) within a fixed window (e.g. 14 days from exposure).
   - Activation = share of adopters reaching the value moment (e.g. completed an export) within the window.
   - Repeat use / retention = share of activated cohort returning in week 2, 4, 8 (state cohort definition and window).
   - Frequency or depth: uses per active user.
3. **Tracking plan** (table): event name in object_action form (`report_exported`), trigger, properties (format, size), owner. Consistent naming across the product.
4. **Funnel**: discovery → first use → value moment; find the biggest drop.
5. **Cohorts**: compare users who adopted vs not on retention; note this is correlation, not cause.
6. **Segments**: plan, role, platform, new vs existing users.
7. **Qualitative check**: a few user interviews to explain the numbers.

## Pitfalls
- Counting clicks instead of the value moment.
- No exposure baseline: low usage may mean low discoverability.
- Tracking personal data without a legal basis or consent where required.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
