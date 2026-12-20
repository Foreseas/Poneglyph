---
name: run-weighted-decision-matrices
description: "use this when choosing between 3–8 complex options with competing trade-offs (such as software vendors, job offers, apartments, project approaches or locations): defining criteria, assigning weights that sum to 100 %, scoring options on a consistent scale with evidence, computing weighted totals, running sensitivity checks and spotting bias. Not for simple task prioritisation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "productivity, decision-matrix, multi-criteria, trade-offs, comparison, strategy"
  example-task: "Compare four apartments using weighted criteria for commute, rent, light, size and noise."
---
# Run weighted decision matrices

## Steps
1. **State the decision** and filter out options that fail any non-negotiable dealbreaker first.
2. **Choose 5–8 independent criteria** (avoid counting the same factor twice under two names).
3. **Assign weights** summing to 100 % (or 1–5) **before** scoring options so you don't rig weights for a favourite.
4. **Define the scoring scale** (e.g. 1 = poor, 3 = acceptable, 5 = excellent) with concrete anchors per criterion ("5 = commute < 20 min, 3 = 20–40 min, 1 = > 40 min").
5. **Score each option** using evidence; note assumptions for missing data.
6. **Compute weighted scores**: `sum(weight × score)` per option and rank.
7. **Sensitivity check**: perturb the top weights (e.g. ±10 %) and **re-normalise all weights to 100 %** before recalculating; report how sensitive the ranking is to weight changes (a rank reversal shows the decision depends heavily on priority assumptions, not automatically that options are tied — gather better evidence or clarify priorities).
8. **Gut check**: if the mathematical winner feels wrong, identify the unstated criterion you forgot to include — do not quietly fudge scores.

## Pitfalls
- Too many criteria (15+) dilute what actually matters.
- Scoring without anchors turns numbers into disguised opinions.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
