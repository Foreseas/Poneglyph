---
name: choose-vector-index-settings
description: "Use this when configuring a vector database or index (pgvector, FAISS, HNSW in Qdrant/Weaviate/OpenSearch/Elasticsearch) for similarity search. Covers distance metric matching the embedding model, normalization, HNSW m/ef parameters, IVF lists/probes, filtered search behavior, quantization, and measuring recall vs exact search."
metadata:
  version: "1.0.1"
  tags: "vector-index, hnsw, pgvector, faiss, ann-search, embeddings, recall"
  example-task: "Our pgvector HNSW search returns fewer than 10 results when filtering by tenant and recall seems poor. Tune the index."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Choose vector index settings

## Decision table

| Situation | Do |
| --- | --- |
| Metric | use what the embedding model was trained for (usually cosine; inner product on normalized vectors equals cosine) |
| HNSW | m 16-32, ef_construction 64-200; raise ef_search at query time for recall |
| Selective filters (tenant) | partial indexes per large tenant, iterative scan (pgvector 0.8+), or pre-filter-aware engines |
| Memory pressure | halfvec / scalar or binary quantization with rescoring |

## Commands and code

```sql
CREATE INDEX ON docs USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 128);
SET hnsw.ef_search = 100;
SET hnsw.iterative_scan = relaxed_order;  -- pgvector 0.8+, helps filtered queries; strict_order keeps exact distance order
SELECT id FROM docs WHERE tenant_id = 7 ORDER BY embedding <=> :q LIMIT 10;
```

## Pitfalls

- Post-filtering ANN results returns too few rows when the filter is selective.
- Using L2 index ops with cosine-trained embeddings degrades ranking unless vectors are normalized.
- Measure recall@k against exact (sequential) search on a sample; defaults are not always enough.
- Building HNSW on big tables needs maintenance_work_mem; otherwise builds are very slow.
