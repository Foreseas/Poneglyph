# Verify search ranker optimizations by equivalence: background

## Notes
Exhaustive differential tests across thousands of (doc, term) pairs catch subtle fast-path false negatives far faster than manual spot checks.

## Result format
Corpus pair count tested, exact mismatch count (must be 0), edge-case list verified (diacritics/ß/ties) and before/after cold + warm timings.

## Failure cases
- Lazy pre-check skips a document that the full scorer matched: widen the pre-check normalization to match the exact tokenizer rules before shipping.
- Float summation order changed scores by 1e-12 and broke ties: use integer/scaled fixed-point scores or explicit deterministic secondary sort keys (e.g. id).

## Sources (checked 2026-12-22)
- SQLite / Lucene deterministic scoring and testing practices (lucene.apache.org)
- Differential testing principles (research.swtch.com / Hypothesis property & oracle testing docs)
