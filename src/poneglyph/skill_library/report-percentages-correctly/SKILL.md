---
name: report-percentages-correctly
description: "use this when writing or checking numbers in reports, articles or slides that involve percentages and changes: percent change, percentage points, base effects, averaging rates, compound annual growth, relative versus absolute risk, rounding, and wording that does not mislead. Not for statistical tests."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "data, percentages, numeracy, reporting, growth-rates, statistics"
  example-task: "Check a slide saying 'conversion rose from 2 % to 3 %, a 1 % increase'."
---
# Report percentages correctly

## Rules
1. **Percent change** = `(new − old) ÷ old × 100` for strictly positive starting values (from 2 % to 3 % is **+1 percentage point** or **+50 %**); when the starting value is **zero or negative**, percentage change is undefined or misleading — report absolute change and starting/ending values instead.
2. **Percentage points** (pp) for differences between percentages; say which you mean.
3. **Base matters**: always give the starting value or absolute numbers ("from 40 to 60 customers, +50 %").
4. **Decreases and increases are not symmetric**: −50 % then +50 % ends at 75 % of the start.
5. **Do not average percentages** of groups of different size; compute from totals.
6. **Growth over several years**: CAGR = (end ÷ start)^(1/years) − 1, not total growth ÷ years.
7. **Relative vs absolute risk**: "risk halved" may mean 2 in 1,000 → 1 in 1,000; report both.
8. **Percent of what?** Name the denominator ("of all orders", "of returning customers").
9. **Rounding**: round consistently; shares may not sum to 100 % — add a note.
10. **Small numbers**: with tiny bases, report counts ("3 of 12") instead of percentages.

## Wording
- "rose by 5 percentage points to 25 %", "fell by a quarter (−25 %)".
- Avoid "a 200 % decrease" for nonnegative quantities starting above zero (a nonnegative measure cannot fall by more than 100 %; quantities that can go negative, like profit, should be reported as absolute swings).

## Pitfalls
- "X times more" ambiguity: prefer "three times as many".

Background, result format, failure cases and sources: [references/background.md](references/background.md).
