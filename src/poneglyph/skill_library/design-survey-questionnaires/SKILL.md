---
name: design-survey-questionnaires
description: "use this when someone writes or reviews a questionnaire for customers, employees, members, students or research participants (online survey, feedback form, market research poll): question wording traps such as leading, loaded and double-barrelled items, balanced answer scales, neutral and don't-know options, question order effects, screening and branching, sample size and margin of error, response bias, pretesting, and consent and data minimisation. Not for analysing results with statistical tests (choose-statistical-tests-for-comparisons)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "research, survey-design, questionnaire, umfrage, fragebogen, likert-scale, sampling, margin-of-error, customer-feedback"
  example-task: "A gym wants to survey its 2,000 members about new opening hours and a price increase; review its draft questions and say how many answers it needs."
---

# Design survey questionnaires

## When to use / not

Use for designing or reviewing a self-completed survey. Not for statistical analysis of the answers, not for interview guides with open conversations.

## Plan first

1. Write the 3-5 decisions the survey must inform; every question maps to one. Drop the rest (length kills completion; aim for under 10 minutes).
2. Define the population and how people are invited. A link posted publicly gives a self-selected sample: report it as opinions of respondents, not of all customers.

## Question wording checklist

| Problem | Bad | Better |
| --- | --- | --- |
| Double-barrelled | "How satisfied are you with price and opening hours?" | two questions |
| Leading / loaded | "How much do you like our improved app?" | "How would you rate the app?" |
| Assumes facts | "How often do you use the sauna?" for all | filter: "Have you used the sauna in the last 3 months?" |
| Vague quantifiers | "regularly", "often" | concrete periods: "in the last 4 weeks", counts |
| Agree/disagree batteries | 15 statements "agree ... disagree" | item-specific questions; acquiescence bias favours "agree" |
| Hypothetical prices | "Would you pay 10 euros more?" | treat as weak signal; ask about trade-offs or past behaviour |
| Missing options | single choice without "other" | mutually exclusive, exhaustive, "other (please specify)" |

## Scales

- Balanced with equal positive and negative points and labelled ends (ideally every point), same direction throughout.
- 5 or 7 points for bipolar scales; offer "don't know" / "not applicable" when lack of knowledge is plausible, separate from the midpoint.
- Keep the scale type constant within a block; do not mix 1-5 and 1-10.

## Order and flow

- Easy, relevant questions first; sensitive and demographic questions at the end, optional where possible.
- General before specific (otherwise the specific question colours the general one). Randomise option order for unordered lists.
- Use branching so people only see questions that apply to them; avoid forced answers except for screening.

## Sample size

Margin of error at 95 % for a proportion: 1.96 * sqrt(p(1-p)/n); p = 0.5 is the worst case. n = 385 gives about +/-5 points for large populations; for a finite population N use n_adj = n / (1 + (n-1)/N) (N = 2,000 -> about 323 completes). This only covers random sampling error, not self-selection or non-response bias.

## Before launch

Pretest with 5-10 people from the target group (think aloud), check mobile layout, time it, test every branch. Collect only needed personal data, state purpose, storage and contact (GDPR information duty); anonymous means no email, IP or free-text identifiers.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
