---
name: write-user-stories-with-acceptance-criteria
description: "use this when you turn requirements into backlog items for a software team: user story format, INVEST checks, splitting large stories, acceptance criteria as rules or Given-When-Then scenarios, definition of ready and examples for edge cases. Not for project status reports or OKRs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "requirements, user-stories, acceptance-criteria, agile, backlog, gherkin"
  example-task: "Write user stories and acceptance criteria for 'customers can reset their password'."
---
# Write user stories with acceptance criteria

## When to use / not
- Use for backlog items that developers and testers work from.
- Not for status reporting (see write-status-reports) or goal setting (write-okrs).

## Steps
1. **Story**: "As a <user type>, I want <capability> so that <benefit>." The benefit explains priority.
2. **INVEST check**: Independent, Negotiable, Valuable, Estimable, Small (fits one iteration), Testable.
3. **Split large stories** by workflow step, business rule, data variation, happy path vs edge cases, or interface — not by technical layer.
4. **Acceptance criteria** (3–8 per story), testable and unambiguous:
   - Rule list: "Reset link expires after 30 minutes."
   - Scenario form:
     ```
     Given a registered user on the reset page
     When they request a reset for their email
     Then a reset link is sent and a neutral confirmation is shown
     ```
5. **Include edge cases and non-functional needs**: errors, limits, permissions, accessibility, performance, security.
6. **Out of scope** line to prevent creep.
7. **Definition of ready**: criteria agreed, dependencies known, designs linked, estimate done.

## Pitfalls
- Stories that describe solutions ("add a dropdown") instead of needs.
- Criteria like "works well" or "fast" without numbers.
- One story covering a whole feature for months.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
