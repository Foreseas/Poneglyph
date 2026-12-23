---
name: run-a-pre-mortem-workshop-before-a-major-project-launch
description: "use this when facilitating a 45-to-60-minute prospective hindsight session before a product launch, migration, or major event to surface hidden failure modes while there is still time to prevent them. Not for post-incident root-cause analysis."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "communication, risk-management, pre-mortem, project-management, workshops"
  example-task: "Facilitate a 45-minute pre-mortem with engineering, ops, and support two weeks before a billing system launch."
---
# Run a pre-mortem workshop before a major project launch

## When to use / not
- A high-stakes project, launch, or migration is planned and you want candid risk discovery before groupthink locks in.
- Analyzing an outage that already happened (use a blameless postmortem instead).

## Steps
1. Invite 5 to 10 people across roles who will build, operate, or support the project, and share a 1-page launch brief beforehand.
2. Frame the exercise explicitly: 'Imagine it is six months after launch and this project failed badly. Why did it happen?'
3. Run 10 minutes of silent, independent writing so every participant lists specific failure causes without being anchored by senior voices.
4. Go round-robin collecting one failure mode per person on a shared board until all unique risks are captured, grouping duplicates.
5. Score risks on a clear 3x3 Likelihood x Impact matrix (High=3, Medium=2, Low=1; prioritize every High-Impact / High-or-Medium-Likelihood item first) and select the top 3 to 5 existential threats.
6. For each selected risk, assign one named owner, a concrete preventive safeguard (with pre-launch due date), and an explicit early-warning indicator plus rollback plan.

## Pitfalls
- Running the pre-mortem the day before launch when there is no schedule room left to act on findings.
- Allowing leaders to dismiss raised risks ('that won't happen') during the brainstorming phase.
- Ending with a long list of fears instead of 3–5 owned mitigations with due dates.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
