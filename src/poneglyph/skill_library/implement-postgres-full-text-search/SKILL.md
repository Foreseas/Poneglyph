---
name: implement-postgres-full-text-search
description: "Use this when adding search over text columns in PostgreSQL without a separate search engine. Covers tsvector generated columns, GIN indexes, language configurations, websearch_to_tsquery for user input, ranking, prefix search, pg_trgm for typos and LIKE, and when to move to a dedicated engine."
metadata:
  version: "1.0.1"
  tags: "full-text-search, tsvector, pg-trgm, gin-index, websearch-to-tsquery, postgresql, search"
  example-task: "Add product search with stemming in German and English, typo tolerance for short names, and ranking; current ILIKE '%term%' scans 2M rows."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Implement postgres full text search

## Decision table

| Situation | Do |
| --- | --- |
| Word search with stemming | generated tsvector column + GIN, query with websearch_to_tsquery |
| Substring or fuzzy match (names, codes) | pg_trgm GIN index; filter with the % operator or ILIKE (indexable), rank with similarity() |
| Multiple languages | store language per row and use regconfig column, or one tsvector per language |
| Need facets, synonyms at scale, typo-tolerant relevance tuning | dedicated engine (OpenSearch, Meilisearch) |

## Commands and code

```sql
ALTER TABLE product ADD COLUMN tsv tsvector GENERATED ALWAYS AS
  (setweight(to_tsvector('german', coalesce(name,'')), 'A') || setweight(to_tsvector('german', coalesce(descr,'')), 'B')) STORED;
CREATE INDEX ON product USING gin (tsv);
SELECT id, ts_rank(tsv, q) r FROM product, websearch_to_tsquery('german', :q) q WHERE tsv @@ q ORDER BY r DESC LIMIT 20;
CREATE EXTENSION pg_trgm; CREATE INDEX ON product USING gin (name gin_trgm_ops);
```

## Pitfalls

- to_tsquery on raw user input throws syntax errors; use websearch_to_tsquery or plainto_tsquery.
- The text search config in the query must match the one in the index expression or the index is not used.
- ts_rank is computed for every match; rank only a limited candidate set on big result sets.
- pg_trgm needs at least 3 characters to be useful.
