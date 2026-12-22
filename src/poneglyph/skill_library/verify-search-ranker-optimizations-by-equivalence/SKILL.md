---
name: verify-search-ranker-optimizations-by-equivalence
description: "use this when speeding up a search index, scorer, tokenizer or ranker with precomputed tables, caches, inverted lists or lazy substring pre-checks and you need proof that scores and rankings stay identical across edge characters. Not for benchmarking wall-clock latency alone (see benchmark-cli-commands-with-hyperfine)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, search, performance, testing, equivalence"
  example-task: "Add a lazy substring pre-check and precomputed stem table to an in-memory search ranker and prove zero score drift across every indexed token pair including umlauts and ß."
---
# Verify search ranker optimizations by equivalence

## When to use / not
- Use when refactoring or optimizing deterministic text search, ranking or filtering engines.
- Not for pure approximate ANN vector search where exact score equality is intentionally traded for recall, and not for raw latency profiling without correctness checks.

## Steps
1. Keep the original simple scorer/tokenizer temporarily as the reference oracle in your test suite (do not overwrite it before capturing equivalence).
2. Build an exhaustive differential test over the real corpus—not just 5 toy ASCII strings—testing every (document, token/stem) pair and full representative query set across edge cases: case-folding, Unicode diacritics, umlauts, German ß/ss, punctuation, hyphens, contractions and empty queries.
3. Assert exact equality on BOTH numeric scores (within tiny float tolerance only if order-independent sums differ) AND ordered result IDs including tie-breaking stability.
4. Benchmark cold-start and steady-state query latency separately (e.g. cold index build vs warm repeated searches) so you verify the optimization actually helped the slow path.
5. Once equivalence and speedup both pass, remove duplicated production code paths (keeping only a clean oracle or golden test fixture in tests).

## Pitfalls
- Fast-pathing ASCII lowercase without checking German ß -> ss or accented Unicode NFC/NFD normalization: silently drops real matches.
- Testing only top-1 hit equality instead of full score/rank vectors: hides silent tie-break regressions until corpus size grows.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
