---
name: record-findings-as-evidence
description: "Use for security hunt reports, code reviews, audits, and investigations where each finding or claim must be checkable. Record confidence with reasons, coverage, limitations, locations, observed evidence, and open unknowns with what would settle them; summarize first and disclose checks not performed."
metadata:
  version: "1.0.1"
  tags: "evidence-records, evidence, findings, confidence, coverage, limitations, investigation, audit, code-review, security-hunting, report, reproduction, unknowns"
  requires: "evidence-review"
  example-task: "Turn these security review notes into a finding report with evidence, confidence, examined coverage, limitations, and unresolved questions."
  status: "unverified"
  not-checked: "own method without outside sources; whether it makes reports better was not tested"
---

# Record findings as evidence

Use when a reader must distinguish observations from interpretations and verify
claims without trusting the author's certainty. Inputs are review notes, captured
outputs, reproduction steps, and the examination scope; output is a short summary
and one traceable record per finding. This skill formats evidence, not test plans:
use `security-hunt-reasoning` to prioritize hunts or `review-code-for-security-flaws`
to trace code. To decide which findings of a review you received to apply, use
`verify-review-findings-before-applying`. It does not authorize new testing or
external disclosure.

## Method

1. State the claim precisely, including the affected target/version and conditions.
   Separate observed behavior, inferred mechanism, and possible impact.
2. Attach observed output or a minimal reproduction with actual versus expected
   results. Record the check method, environment, and time if relevant; redact
   secrets and personal data without removing the facts needed to judge the claim.
3. Give locations a reader can reopen: file:line plus revision, URL plus capture
   reference, or request method/path plus a sanitized request/response reference.
4. State coverage: what was examined, X of Y units with the unit defined, exclusions,
   and what was not checked. If Y is unknown, say so; do not invent completeness.
5. List limitations separately: missing access, unavailable tools, sampling,
   stale captures, or ambiguous controls, and how each restricts the conclusion.
6. Assign high/medium/low confidence with a reason: high needs repeatable direct
   support and relevant coverage; medium has meaningful gaps; low is tentative.
   Downgrade confidence for partial coverage and narrow the claim accordingly;
   severity is not confidence, and no observed failure does not prove safety.
7. For every open unknown state what would settle it: a specific authorized check,
   missing artifact, or observation and the expected discriminating result.
8. Put the finding summary, confidence, and decisive gaps first. Page lengthy
   records with stable IDs and continuation points, or provide details on request.
   Do not hide limitations or contradicting evidence in omitted pages.

## Compact record template

```yaml
id: F-001
claim: "Bounded statement about target/version and conditions"
verification: "Observed | Inferred | Unverified"
confidence: "low - reason, including the effect of incomplete coverage"
coverage: "2 of 5 endpoints examined; remaining 3 and other roles not checked"
limitations: ["No second-role session; cross-role impact cannot be concluded"]
locations: ["src/example.py:42 @ revision", "GET /example; capture R-001"]
evidence: "Method/environment; observed output or repro; expected vs actual"
open_unknowns:
  - question: "Does the rule differ for the second role?"
    what_would_settle_it: "Authorized paired-role check with the same test object"
```

## Errors and completion

- No supporting evidence: retain the candidate as **Unverified**, with low
  confidence, the missing evidence, and what would settle it; do not silently drop it.
- Conflicting evidence: record both observations and their conditions, lower
  confidence, and name the comparison needed to resolve the disagreement.
- Never claim a check or live run that did not happen; distinguish proposed steps,
  supplied historical captures, static review, and checks actually performed.
- Done when each summary points to a record whose claim, support, coverage,
  limitations, locations, confidence reason, and remaining unknowns are explicit.
