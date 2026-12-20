---
name: write-architecture-decision-records
description: "use this when a software team needs to record an important technical decision in a lightweight document: when to write an ADR, a template with context, options, decision and consequences, statuses, numbering, storing ADRs next to the code and superseding old ones. Not for API specs or READMEs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "documentation, adr, architecture, decision-log, software-design, engineering"
  example-task: "Write an ADR for choosing PostgreSQL over MongoDB for a new order service."
---
# Write architecture decision records

## When to use / not
- Use for decisions that are costly to reverse or that people will later ask "why?" about: frameworks, databases, protocols, hosting, major patterns, security approaches.
- Not for API contracts (see design-openapi-descriptions, evolve-api-contracts) or project READMEs (write-readme-files).

## Template (Markdown, one file per decision)
```
# NNNN. Short decision title
Status: Proposed | Accepted | Deprecated | Superseded by NNNN
Date: YYYY-MM-DD
Deciders: roles or team
## Context
Problem, forces, constraints, facts (with numbers and links).
## Options considered
1. Option A – pros / cons
2. Option B – pros / cons
## Decision
We will … because …
## Consequences
Positive, negative, follow-up work, what becomes harder.
```

## Rules
- Store in the repository (e.g. `docs/adr/`), numbered sequentially, reviewed via pull request.
- Write it when deciding, not months later; keep it to one or two pages.
- Never rewrite an accepted ADR's decision; write a new ADR that supersedes it and link both.
- Record rejected options; they prevent re-discussion.
- Link ADRs from code or docs where the decision matters.

## Pitfalls
- ADRs for trivial choices create noise.
- Context without facts ("it's faster") is not reviewable.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
