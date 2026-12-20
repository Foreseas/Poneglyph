---
name: write-good-bug-reports
description: "use this when you report a software bug or triage incoming bug reports: a clear title, exact steps to reproduce, expected vs actual result, environment and version, logs and screenshots, severity vs priority, minimal reproduction and removing personal data. Not for debugging the code yourself."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "testing, bug-report, issue-tracking, reproduction, triage, quality-assurance"
  example-task: "Write a bug report: the export button produces an empty file in Firefox for large reports."
---
# Write good bug reports

## When to use / not
- Use when filing or improving an issue for a developer team or open-source project.
- Not for debugging or fixing (see the debugging skills).

## Template
1. **Title**: what fails, where, under which condition ("Export creates empty CSV for reports > 10k rows in Firefox 133").
2. **Steps to reproduce**: numbered, starting from a known state, with exact inputs.
3. **Expected result** and **actual result** (quote error messages exactly).
4. **Frequency**: always / sometimes (x of y tries) / once.
5. **Environment**: app version or commit, OS, browser/device, account type, feature flags.
6. **Evidence**: screenshot or short video, console/network logs, request IDs, timestamps with time zone.
7. **Impact**: who is affected, workaround if any.
8. **Severity** (how bad) vs **priority** (how soon); let the team set priority.

## Rules
- One bug per report; search for duplicates first and link related issues.
- Reduce to a minimal reproduction (smallest data and fewest steps).
- Remove passwords, tokens, personal data from logs and screenshots.
- For security vulnerabilities use the project's private disclosure channel, not a public issue.
- Follow the project's issue template.

## Pitfalls
- "It doesn't work" without steps.
- Mixing a feature request into a bug report.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
