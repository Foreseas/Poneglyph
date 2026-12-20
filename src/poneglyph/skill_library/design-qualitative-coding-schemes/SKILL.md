---
name: design-qualitative-coding-schemes
description: "use this when analysing open-ended survey responses, support tickets, reviews or interview transcripts systematically: building a codebook with clear code definitions and examples, combining deductive and inductive coding, handling multi-label items, checking inter-coder agreement, and turning coded text into theme counts and quotes. Not for running interviews."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "research, qualitative-coding, thematic-analysis, codebook, text-analysis, user-research"
  example-task: "Build a codebook to categorise 400 open-ended customer churn survey responses."
---
# Design qualitative coding schemes

## Steps
1. **Read a random sample** (15–20 % or ~30–50 responses) without coding to see the range of answers.
2. **Draft a codebook** (table): code name | short definition | inclusion rule | exclusion rule ("do not use when…") | example quote. Keep level-1 themes to 6–12, with sub-codes beneath if needed.
3. **Decide single-label vs multi-label**: open responses often mention two reasons ("too expensive and slow"); allow multiple codes per item when needed and note whether percentages sum above 100 %.
4. **Pilot-code 20–30 items** (ideally two people independently); compare discrepancies, tighten fuzzy definitions, merge overlapping codes, add missing inductive codes.
5. **Code the full dataset** consistently; keep an `other / uncategorised` code and review it at the end to see if a new theme emerged.
6. **Check consistency appropriately**: for structured codebook reliability, spot-check 10 % of coded items or compute inter-coder agreement (e.g. Cohen's kappa for single-label two-coder tasks, or per-code agreement/kappa when items carry multiple labels); note that reflexive thematic analysis treats coding as interpretive rather than seeking inter-coder reliability.
7. **Report**: counts and shares per theme (with total N), top sub-themes, and 2–3 representative anonymised quotes per theme.

## Pitfalls
- Vague codes ("UX", "other") that swallow half the dataset.
- Changing code definitions halfway through without recoding earlier rows.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
