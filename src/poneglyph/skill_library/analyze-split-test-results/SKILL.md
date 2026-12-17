---
name: analyze-split-test-results
description: "use this when someone ran or plans an online experiment that compares two or more versions of a page, email, price or feature (split test, controlled experiment, conversion test) and asks whether the result is significant, how long to run it, or which variant won: sample size and minimum detectable effect, fixed horizon versus peeking, sample ratio mismatch, guardrail metrics, multiple variants and metrics, and how to report uncertainty. Not for general statistics on survey or lab data (choose-statistical-tests-for-comparisons) and not for setting up analytics links."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "data-analysis, split-test, experiment, conversion-rate, statistical-significance, sample-size, srm, experimentation, testauswertung"
  example-task: "Variant B of our checkout shows 4.3 % conversion against 4.0 % after 5 days with 9,800 and 10,450 visitors; marketing wants to stop now and roll out B. Is that justified?"
---

# Analyze split test results

## When to use / not

Use for online experiments with random assignment of users to variants. Not for observational before/after comparisons (no randomisation -> no causal claim).

## Before the test

1. One **primary metric** decided upfront (e.g. conversion per user), plus guardrails (revenue per user, refunds, page errors).
2. Sample size from baseline rate, **minimum detectable effect (MDE)**, alpha 0.05, power 0.8. Rule of thumb per variant: n ~ 16 * p * (1-p) / delta^2 (delta absolute). Baseline 4 %, MDE +0.4 points -> about 38,400 users per variant.
3. Run whole weeks (at least 1-2 full weekly cycles) to cover weekday effects; fix the end date in advance.
4. Randomise by user, not by pageview, so one person sees one variant.

## Reading the result

| Check | What to do |
| --- | --- |
| **Sample ratio mismatch** | Compare actual split with planned (chi-square test). A p-value below about 0.001 on a 50/50 plan means broken assignment or tracking: do not interpret the result. |
| Peeking | Repeatedly checking a fixed-horizon test and stopping at the first p < 0.05 inflates false positives far above 5 %. Either wait for the planned sample or use a sequential method (e.g. group-sequential bounds, always-valid confidence sequences) chosen before the start. |
| Effect size | Report the absolute and relative difference with a 95 % confidence interval, not just "significant". |
| Practical value | An interval that includes effects too small to matter is not a business win. |
| Several variants or metrics | Correct for multiple comparisons (Holm or Bonferroni) or name one confirmatory comparison in advance. |
| Segments | Segment findings found after the fact are hypotheses for a new test, not results. |
| Novelty and primacy | Look at the effect over time; early spikes often fade. |

For conversion rates use a two-proportion z-test or chi-square; for revenue per user (skewed) use a test on means with large samples, bootstrapping, or winsorised values, decided upfront. Bayesian reporting ("probability B is better") is fine if its prior and stopping rule were fixed in advance; it does not make peeking free.

## Output

Decision line (ship, do not ship, extend to planned size), then table: metric | A | B | difference | 95 % CI | p-value, SRM check, caveats.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
