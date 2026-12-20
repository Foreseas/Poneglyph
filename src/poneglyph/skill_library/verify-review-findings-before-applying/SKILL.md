---
name: verify-review-findings-before-applying
description: "use this when you receive many findings from an external reviewer, audit tool or AI second opinion on code, documents or legal texts and must decide which to apply: requiring a primary source or a reproduction per finding, testing against the old version, and recording accepted and rejected items. Not for writing reviews."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "review, quality-assurance, verification, second-opinion, evidence, triage"
  example-task: "An AI review lists 60 issues in our documentation set; decide which to accept."
---
# Verify review findings before applying

## When to use / not
- Use for triaging review output before changing anything.
- Not for performing a code review (see review-pull-requests).

## Steps
1. **List findings** in a table with an ID each; split combined findings.
2. **Evidence rule**: accept a finding only with (a) a primary source opened now (spec, statute, official doc) or (b) a local reproduction or failing test. "The reviewer said so" is not evidence.
3. **Verify by finding type**: for reproducible software bugs, run the repro against the unchanged version so it fails before and passes after the fix; for editorial, factual or legal findings, compare the claim directly against the source text and primary authority.
4. **Check citations**: court decisions, standards, API names — open each one; reviewers, especially AI, invent or misquote sources.
5. **Measure side effects**: for changes to ranking, scoring or formats, compare results on the full test set before and after, not only the cases the reviewer named.
6. **Decide per item**: accept / reject / defer, with one line of reason.
7. **When a source is dropped**, remove every statement that depended on it.
8. **Record** the table with the decision; it prevents re-discussion.

## Pitfalls
- Applying a large patch blindly because most items look plausible.
- Sending private documents to external reviewers without anonymising them.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
