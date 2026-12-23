# Sync search synonyms and ranking tests when expanding a corpus: background

## Notes
Keeping corpus data, synonym/glossary dictionaries, and search evaluation fixtures versioned in the same commit keeps `git bisect` clean and prevents transient ranking regressions.

## Result format
Atomic corpus + synonym diff with green positive ranking, negative-match, and holdout eval metrics.

## Failure cases
- A new broad document hijacks multiple unrelated negative queries: narrow its description/keywords so it matches only concrete domain triggers.
- Synonym expansion creates false positives across homonyms: restrict synonyms to unambiguous domain phrases or one-way expansions.

## Sources (checked 2026-12-23)
- Robertson & Zaragoza (2009), The Probabilistic Relevance Framework: BM25 and Beyond (Foundations and Trends in Information Retrieval)
- Apache Lucene Documentation, Synonym Graph Token Filter (https://lucene.apache.org/)
