---
name: design-effective-customer-and-user-surveys
description: "use this when writing a customer feedback, product research, event or employee survey that yields unbiased, high-completion data: tying every question to a specific decision, eliminating leading and double-barreled wording, using balanced mutually exclusive scales, applying smart skip logic, keeping completion under 3–5 minutes and pilot-testing before launch. Not for analyzing open-text coding afterward."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "research, surveys, questionnaires, ux-research, feedback, data"
  example-task: "Design a 9-question post-onboarding customer survey to diagnose why trial users drop off in week 2."
---
# Design effective customer and user surveys

## When to use / not
- Use for crafting clearer, lower-bias surveys for customers, users, event attendees or staff (good design reduces bias but never guarantees completely unbiased data).
- Not for coding qualitative open-text transcripts afterward (see design-qualitative-coding-schemes) or live user interviews (see run-customer-interviews).

## Steps
1. **Start with the decisions, NOT a brainstorming wish list**: write down the 2–3 exact decisions the survey will inform; cut every 'nice-to-know' question that would not change what you do.
2. **Respect respondent time (use <3–5 minutes as a pilot target)**: shorter surveys generally earn higher completion rates; verify real completion time in a pilot, show an honest estimate upfront and place demographic/sensitive items at the end.
3. **Eliminate leading, loaded and double-barreled questions**: split `'How fast and helpful was our support?'` into TWO separate questions; replace `'How much do you love our new dashboard?'` with neutral `'How easy or difficult was it to find what you needed on the new dashboard?'`.
4. **Ask about recent concrete behavior, NOT hypothetical futures**: `'How many times did you export a report in the past 14 days?'` produces far more reliable data than `'Would you pay €19/mo for an export feature?'`.
5. **Use balanced, mutually exclusive answer scales**: use standard 5-point labeled scales (e.g. `Very dissatisfied` to `Very satisfied` with an explicit midpoint + `Not applicable / Don't know` where relevant); verify numeric ranges never overlap (`0–5`, `6–10`, NOT `0–5`, `5–10`!).
6. **Keep open-text questions sparse (max 1–2, optional)**: place one targeted open prompt (`'What was the #1 thing that nearly stopped you from finishing setup?'`) right after a rating question to capture the 'why' without fatiguing respondents.
7. **Pilot-test with 3–5 people before sending**: watch them take it, time them, test mobile rendering and skip logic, and fix any confused wording before full distribution.

## Pitfalls
- Making every question mandatory — including ones that do not apply to half the respondents — forcing fake answers or abandonment.
- Sending a 35-question survey with zero segmentation and concluding that 18 responses represent the entire customer base.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
