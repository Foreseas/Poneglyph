---
name: verify-reported-bugs-before-fixing
description: "use this when someone reports a software bug, symptom or suspected root cause and you are about to fix code: checking the affected version, reproducing it against the actual code and logs, classifying it as confirmed, partly confirmed or not confirmed, and only then changing code. Not for writing bug reports or debugging methods in general."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "debugging, triage, reproduction, root-cause, verification, engineering"
  example-task: "A user says 'the scanner skips hosts with an empty homepage'; verify before changing anything."
---
# Verify reported bugs before fixing

## When to use / not
- Use when acting on a reported symptom or a proposed cause.
- Not for writing a report (see write-good-bug-reports) or bisecting regressions (bisect-regressions).

## Steps
1. **Restate the claim** as testable statements: symptom, conditions, suspected cause.
2. **Check the affected version and current code**: confirm the exact version, commit or environment the reporter ran — the claim may refer to an older release or a different build.
3. **Reproduce** with the smallest input; add the edge case the report implies (e.g. empty root page, 404 start page).
4. **Read the logs and state**, not only the exit status: "completed" may hide errors in a sub-step.
5. **Classify each statement**: confirmed / partly confirmed / not confirmed, with the evidence (file and line, log excerpt, test).
6. **Fix only confirmed causes**; write a failing test first, then the fix.
7. **Report back** with the classification, so wrong assumptions do not spread.
8. **Verify counts and metrics directly**: numbers quoted in a bug report can be stale or rounded — query the actual repository, database or logs before relying on them.

## Pitfalls
- Taking the reporter's diagnosis as proven and "fixing" the wrong thing.
- Mocks that never include the failing case.
- Declaring success because a wrapper returned 0 while the child process failed.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
