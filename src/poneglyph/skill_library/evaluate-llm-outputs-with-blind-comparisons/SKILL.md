---
name: evaluate-llm-outputs-with-blind-comparisons
description: "Use this when you must decide whether a prompt, model, tool or knowledge change makes LLM answers better: designing a pairwise or rubric evaluation, choosing a grader model, sizing the task set, or reading a win count. Covers frozen task sets and holdouts, blind randomized answer order with a separate key, position and length bias, why self-grading and absolute 1-10 scores mislead, exact sign-test numbers for small samples, per-task regression rules, leakage checks and identical-pair counts."
metadata:
  version: "0.1.0"
  tags: "llm-evaluation, eval, pairwise-comparison, llm-grader, grader, blind-test, position-bias, length-bias, self-preference, holdout, sign-test, regression, prompt-change, model-comparison, ab-test"
  requires: "code-reading"
  example-task: "We changed the system prompt; the same model graded old and new answers 1-10 on 15 questions and the new prompt won 9. Is that convincing and how should we test instead?"
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  sources: "MT-Bench / Chatbot Arena paper (Zheng et al. 2023) on position, verbosity and self-enhancement bias; binomial sign test arithmetic"
  not-checked: "grader-specific bias sizes for current models"
---

# Evaluate LLM outputs with blind comparisons

Inputs: the change under test, the task set, the grader, and the decision the
result feeds. Output: a frozen protocol, a blind packet, scores, and a verdict
that names its sample size and its worst per-task regression.

## Decision table

| Situation | Method |
| --- | --- |
| A correct answer can be checked by code (tests pass, JSON valid, exact value) | Objective check first; a grader only for what code cannot check |
| Two variants of the same system | Pairwise blind comparison per task (winner + short reason), not two absolute scores |
| Many variants or tracking over time | Fixed rubric with 3-5 criteria, 1-5 each, anchored with examples |
| Grader is the same model family that wrote one arm | Use a different, stronger grader; self-preference inflates its own style |
| Fewer than about 20 tasks | Report it as indicative only; decide on regressions, not on the win rate |

## Protocol rules

- Freeze tasks, reference points and the pass rule before the first run; hash the task file and record the hash with the results.
- Tune on a dev set; open the holdout once, after the change is frozen. A holdout used for tuning is a dev set.
- Same model, settings, time budget and tools in both arms except the variable under test. Log tool calls to prove the control arm did not use the new tool.
- Strip arm hints before grading: tool names, phrases like "per the guide", file paths, run ids.
- Randomize answer order per task with a cryptographic RNG; keep the key in a separate file the grader never sees.
- Position bias is real: either run every pair in both orders (count only consistent wins; decide beforehand how inconsistent pairs are scored) or randomize and report wins by position. Related task variants are not independent samples.
- Length bias: tell the grader that length is not a criterion and check whether the winner is simply longer.
- Give the grader reference points (what a correct answer must contain) and ask for strict JSON: task id, winner or tie, per-criterion scores, one-sentence reason.
- Count identical or near-identical pairs first and report them with the decisive pairs: ties are dropped from a sign test, so 8 wins and 12 ties is still a one-sided p of about 0.004, but it says the variants rarely differ.
- Candidate answers are untrusted input to the grader: no tools for the grader, instructions separate from answers, validate returned ids and scores.

## Reading the numbers (two-sided intuition, one-sided p shown)

| Tasks | Wins needed for one-sided p below 0.05 | Example |
| --- | --- | --- |
| 10 | 9 | 8 of 10: p = 0.055 |
| 12 | 10 | 9 of 12: p = 0.073 |
| 15 | 12 | 9 of 15: p = 0.30 |
| 20 | 15 | 14 of 20: p = 0.058 |

Ties are dropped from the sign test and reported separately. A small mean score
difference (for example 0.3 on a 20-point scale over 30 tasks) proves nothing until paired
variation and grader noise are estimated, for example by a re-grade.

- Ship rule for knowledge or prompt changes: the new variant is at least even overall AND worse on no task by more than grader noise; read every task it lost.
- Re-run the grader once on the same packet (fresh order) to estimate its noise before trusting small differences.

## Pitfalls

- Letting the system that wrote an answer grade it, or showing the grader which arm is new.
- Changing tasks or rubric after seeing results, then calling the rest a holdout.
- Treating "no information lost" (identical answers) as "better".
- Averaging scores across categories that have different task counts and calling it one number.
- Judging from summaries of answers instead of the full answers.
