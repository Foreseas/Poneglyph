---
name: sync-search-synonyms-when-expanding-a-corpus
description: "use this when adding a large batch of new documents or skills to a BM25/TF-IDF search index and needing to update bilingual synonym/glossary maps and run both positive ranking and negative-match regression suites atomically. Not for training neural embedding models."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, search, bm25, synonyms, evaluation, testing"
  example-task: "Merging 200 new documents into a BM25 search corpus shifted average document length (avgdl) and broke a German query; sync synonyms and re-verify ranking suites."
---
# Sync search synonyms and ranking tests when expanding a corpus

## When to use / not
- Use whenever bulk-adding documents (for example, >10 % corpus growth) or bilingual content to a lexical/hybrid search index.
- Not for pure vector-database HNSW tuning without lexical BM25 components.

## Steps
1. **Understand why bulk additions shift rankings:** adding hundreds of documents alters global **IDF** weights and **average document length (`avgdl`)** in BM25, which can cause previously passing queries to flip rank or trip negative-match thresholds.
2. **Pair corpus additions with validated synonym/glossary updates atomically:** add only **validated** domain stem/synonym mappings in the same PR/release, explicitly testing ambiguous terms so polysemous words do not pollute unrelated queries.
3. Run the **full evaluation triad** before merging: (1) **positive ranking/recall tests**, (2) **no-match / negative-query suites** (ensuring out-of-scope queries still return no match), and (3) an **untouched holdout evaluation set** (never tune directly on holdout queries).
4. When a previously passing query flips to a new neighbor document, inspect **term-level score breakdowns** (missing glossary mapping vs. overly broad trigger words in the new document) instead of blindly lowering global confidence floors.
5. Fix root causes cleanly: add missing bilingual glossary pairs (e.g., verb/noun equivalents) or tighten overly generic terms in the colliding document's title/description.
6. Update negative-query fixtures **only** when a genuinely new topic now legitimately covers a query that used to have no document in the corpus—document every fixture update explicitly.

## Pitfalls
- Merging 200 new English documents first and planning to 'add German synonyms next week'—breaks cross-lingual ranking immediately.
- Running only unit/no-match tests while skipping positive ranking tests or holdout gates during bulk content imports.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
