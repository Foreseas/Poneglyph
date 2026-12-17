---
name: choose-statistical-tests-for-comparisons
description: "use this when someone wants to compare groups or measurements in survey, lab, school, clinic or business data and asks which statistical test to use or how to report it: independent versus paired designs, Welch t-test as default, when rank tests fit and what they actually test, chi-square versus Fisher for counts, correlation, several groups, multiple comparisons, effect sizes and confidence intervals, and common misreadings of p-values. Not for online experiments with random traffic splits (analyze-split-test-results)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "data-analysis, statistics, t-test, welch, mann-whitney, chi-square, effect-size, p-value, statistischer-test, signifikanztest"
  example-task: "A teacher compares exam scores of 18 students taught with a new method and 22 with the old one; she ran a Shapiro-Wilk test, then a Student t-test, and wants to report that the new method works."
---

# Choose statistical tests for comparisons

## When to use / not

Use for choosing and reporting a test on existing data. Not for online experiments (analyze-split-test-results), not for building predictive models.

## First questions

1. Outcome type: continuous, ordinal (Likert item, ranks), binary or counts?
2. Design: **independent** groups or **paired / repeated** measurements on the same units? Paired data analysed as independent loses power and is wrong.
3. How many groups? Was there randomisation (causal claim) or only observation (association)?

## Decision table

| Situation | Default | Notes |
| --- | --- | --- |
| 2 independent groups, continuous | **Welch t-test** | Do not pick Student vs Welch by a variance pre-test; Welch is safe when variances are equal too. |
| Same units measured twice | paired t-test on the differences | Check the distribution of the differences, not of each measurement. |
| 2 independent groups, ordinal or heavy outliers | Mann-Whitney U (Wilcoxon rank-sum) | Tests whether values in one group tend to be larger; it is a test of medians only if both distributions have the same shape. |
| Paired ordinal | Wilcoxon signed-rank | |
| 3+ independent groups | Welch ANOVA, then Games-Howell; ordinal: Kruskal-Wallis then Dunn with Holm | Run post-hoc tests only for the planned question. |
| 2 x 2 or larger table of counts | chi-square test of independence | If any expected count is below 5, use Fisher's exact test. Paired yes/no (before/after): McNemar. |
| Two continuous variables | Pearson r with CI (linear), Spearman rho (monotonic or ordinal) | Always plot first; correlation is not causation. |
| Adjusting for other variables | regression (linear, logistic) | |

## Pitfalls

- **Normality pre-tests** (Shapiro-Wilk) to choose a test are discouraged: with small n they miss problems, with large n they flag trivial ones. Look at plots; with moderate n the t-test is robust to non-normality, not to strong outliers.
- **Multiple tests**: many outcomes or subgroups -> Holm correction or one pre-named primary outcome.
- **p-value** is not the probability that the hypothesis is true and not the size of the effect; p > 0.05 is not proof of no difference.
- Report **effect size with 95 % CI** (mean difference, Cohen's d or Hedges' g for small samples, odds ratio, r), n per group, test name and exact p.
- Small non-random samples: describe the limits; no causal wording without randomisation.

## Output

Recommended test with one-line reason, assumptions checked, a reporting sentence template, e.g. "Mean difference 6.2 points (95 % CI 1.1 to 11.3), Welch t(35.4) = 2.47, p = .018, Hedges' g = 0.77, n = 18 vs 22."

Background, result format, failure cases and sources: [references/background.md](references/background.md).
