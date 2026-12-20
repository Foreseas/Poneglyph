---
name: review-pull-requests
description: "use this when you review a pull request or merge request from a colleague: what to look at in which order (design, correctness, tests, readability), writing kind and specific comments with severity labels, response time and when to approve, plus how authors keep PRs small. Not for security-only reviews."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "code-review, pull-request, collaboration, quality, git, engineering"
  example-task: "Review a 400-line PR that adds a payment retry feature and write the comments."
---
# Review pull requests

## When to use / not
- Use for everyday human code review.
- Not for dedicated security reviews or dependency supply-chain checks.

## Order of review
1. **Purpose**: read the description and linked issue; does the change make sense at all?
2. **Design**: right place, fits the architecture, no unneeded complexity.
3. **Correctness**: edge cases, error handling, concurrency, data migrations, backwards compatibility.
4. **Tests**: cover the behaviour, fail without the change, are readable.
5. **Readability**: names, comments explain why, consistent with style guide.
6. **Operational**: logs, metrics, feature flags, docs, config.

## Comments
- Be specific and kind; comment on code, not the person.
- Label severity: `blocking:`, `suggestion:`, `nit:`, `question:`.
- Explain why and, where useful, suggest code.
- Praise good solutions too.
- Move long debates to a call, then summarise in the PR.

## Approve when
- The change improves the overall code health, even if not perfect; nits do not block.
- Respond within about one business day; slow reviews hurt more than imperfect ones.

## For authors
- Keep PRs small (a few hundred lines), one concern each; describe what, why, how tested; self-review first.

## Pitfalls
- Rubber-stamping large PRs without reading.
- Style debates a formatter or linter should settle.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
