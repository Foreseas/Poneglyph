---
name: write-readme-files
description: "use this when you write or improve the README of a software project or repository: what it is and why, quick start that works on copy-paste, installation, usage examples, configuration, how to get help, contributing and licence, with badges and structure kept lean. Not for API reference docs or ADRs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "documentation, readme, open-source, onboarding, markdown, repository"
  example-task: "Write a README for a small Python command-line tool that converts CSV to JSON."
---
# Write README files

## When to use / not
- Use for the front page of a repository or package.
- Not for full API references or decision records (see write-architecture-decision-records).

## Structure
1. **Name + one-sentence description** of what it does and for whom.
2. **Why / features**: 3–5 bullets; a screenshot or GIF for visual tools.
3. **Quick start**: the shortest path to a working result, commands that run on copy-paste, with expected output.
4. **Installation**: requirements with versions, supported platforms, install commands per package manager.
5. **Usage**: common tasks with examples; link to full docs.
6. **Configuration**: options, environment variables, defaults (table).
7. **Help and troubleshooting**: where to ask, known issues.
8. **Contributing**: link to CONTRIBUTING.md, how to run tests.
9. **Licence**: name and link to LICENSE file; credits.

## Rules
- Test the quick start in a clean environment before publishing.
- Keep commands in fenced code blocks with the language; no prompts like `$` inside copyable blocks, or be consistent.
- Use relative links to files in the repo; check they work.
- Keep it current: update with every user-facing change.

## Pitfalls
- Starting with history or badges instead of what the project does.
- Secrets, internal URLs or personal paths in examples.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
