---
name: estimate-project-durations-with-ranges
description: "use this when someone must say how long a project, renovation, thesis, event preparation, product launch or other multi-step piece of work will take, or when a deadline estimate keeps slipping: breaking work down, three-point and range estimates, reference-class data from past projects, why task padding fails and where to put buffers, adding up uncertain tasks, critical path and dependencies, and communicating dates as probabilities. Not for sprint mechanics of software teams and not for budgets in money."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 19/20 vs 15/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "productivity, project-planning, estimation, three-point-estimate, pert, planning-fallacy, projektplanung, aufwandsschaetzung, buffer"
  example-task: "A team must tell management when a 9-step office move will be done; each step owner gave one optimistic number and management wants a single date."
---

# Estimate project durations with ranges

## When to use / not

Use for time estimates of multi-step work. Not for money budgets and not for team velocity tracking.

## Steps

1. **Break down** to tasks of about 1-10 working days with a clear done-state; list dependencies and waiting times (approvals, deliveries, permits) separately: they are often the largest part.
2. **Three-point estimate** per task: optimistic O, most likely M, pessimistic P (a realistic bad case, not a disaster). PERT mean = (O + 4M + P) / 6, standard deviation ~ (P - O) / 6.
3. **Reference class**: compare with actual durations of similar past projects (own records, industry data). If similar work historically overran by 40 %, adjust the plan instead of hoping (planning fallacy: people underestimate their own tasks even knowing past overruns).
4. **Add up correctly**: means add; uncertainties do not add linearly. For independent tasks on one path, sigma_total = sqrt(sum of sigma^2). Tasks are often correlated (same cause delays many), so treat this as a lower bound or run a simple Monte Carlo simulation in a spreadsheet.
5. **Critical path**: the longest chain of dependent tasks decides the end date; parallel paths merge and the latest one wins (merge bias makes the end later than any single path's mean).
6. **Buffers**: do not pad every task (work expands to fill it, Parkinson's law, and late starts eat it, student syndrome). Estimate tasks at about their median and put one **project buffer** at the end (often 30-50 % of the critical path's uncertainty), plus feeding buffers where side paths join.
7. **Communicate a range with confidence**, e.g. "50 % by 14 March, 85 % by 4 April", and the key assumptions. A single date should be the high-confidence one if it is a commitment.
8. **Re-estimate** at milestones; track buffer consumption against progress.

## Pitfalls

- Adding people late to a late project slows it down at first (onboarding, coordination).
- Estimates by the person who will not do the work, or anchored by a desired date, are biased; ask the doer first, before revealing targets.
- Holidays, sick leave and other duties: plan with real availability (often 60-70 % of a person's time).

## Output

Task table (task | O | M | P | mean | sigma | depends on), critical path, P50 and P85 dates, buffer size, assumptions and risks.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
