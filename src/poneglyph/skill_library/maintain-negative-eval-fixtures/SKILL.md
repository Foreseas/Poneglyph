---
name: maintain-negative-eval-fixtures
description: "use this when a retrieval, classifier, router or search system's negative/out-of-scope evaluation suite drops below threshold after new features or catalog entries are added: auditing whether failing cases are newly in-scope vs genuine false positives, replacing genuinely covered queries 1:1 with true out-of-scope queries of matching language and size, and fixing true false positives via general ranking rules instead of lowering thresholds. Not for initial positive-set creation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "testing, evaluation, search, retrieval, fixtures, quality"
  example-task: "Triage 16 newly failing negative eval queries after adding 200 new knowledge entries without weakening pass thresholds or overfitting."
---
# Maintain negative eval fixtures

## When to use / not
- Use for keeping negative/abstention evaluation fixtures accurate and strict as a system's legitimate coverage expands.
- Not for blind side-by-side LLM output rating (see evaluate-llm-outputs-with-blind-comparisons) or unit-testing deterministic pure functions.

## Steps
1. **Never lower pass thresholds just to make CI green**: a dropping negative-eval score means either your catalog grew into old out-of-scope topics OR your retriever/classifier regressed on unrelated queries — diagnose which before touching anything.
2. **Classify every failing negative query into two buckets**: (A) **Legitimately now covered** (a real new item genuinely answers the query), or (B) **True false positive** (the returned match is wrong/tangential and the system should still abstain).
3. **Fix Bucket B (true false positives) in the system, NOT by deleting the test**: inspect token overlap, BM25/embedding scores or minimum-support thresholds and apply a general, principled ranking-hygiene improvement (e.g. raising minimum score floor for long queries or improving stopword/IDF weighting) — never hardcode query-specific blocklists.
4. **Version fixture replacements and preserve newly covered positives**: when a Bucket A query is now genuinely in-scope, move or copy it into a positive eval set, bump/version the negative fixture set, and add a fresh out-of-scope query matching the same language, length and domain register (noting that equal counts alone do not guarantee equal difficulty).
5. **Verify zero regression on ALL positive and multilingual eval sets**: after any ranking-hygiene adjustment, re-run every positive benchmark, holdout set and language slice to confirm recall/precision did not drop.
6. **Reserve holdout fixtures strictly for release gates**: never tune parameters or inspect holdout failures during iterative development; evaluate holdouts only at release gates and version any fixture update transparently.
7. **Log the audit trail in the commit message**: state exact counts of 1:1 replacements (with reason) vs general ranking fixes and before/after scores across every suite.

## Pitfalls
- Deleting failing negative tests without 1:1 replacement, silently shrinking test coverage over time.
- Adding hardcoded keyword exceptions for individual test strings, which overfits the dev set and fails in production.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
