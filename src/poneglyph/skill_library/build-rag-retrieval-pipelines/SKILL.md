---
name: build-rag-retrieval-pipelines
description: "Use this when building retrieval-augmented generation over documents: chunking, embeddings, vector search, hybrid search, reranking, citations, and evaluation of retrieval quality. Covers chunk size and overlap trade-offs, metadata filters for permissions, keyword+vector fusion, and measuring recall before tuning prompts."
metadata:
  version: "1.0.1"
  tags: "rag, retrieval, embeddings, vector-search, hybrid-search, reranking, chunking"
  example-task: "Our support chatbot answers from 20k help articles but often misses exact error codes and product names. Improve retrieval."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Build rag retrieval pipelines

## Decision table

| Situation | Do |
| --- | --- |
| Exact terms (codes, names, SKUs) matter | hybrid search: BM25 + vector, fused with reciprocal rank fusion |
| Top results often wrong | retrieve 50, rerank with a cross-encoder to top 5 |
| Chunking | structure-aware (headings, sections) 200-800 tokens with small overlap; keep title/section path in each chunk |
| Permissions | filter by ACL metadata in the query, never post-filter generated answers |

## Commands and code

```python
def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            scores[doc] = scores.get(doc, 0) + 1 / (k + rank + 1)
    return sorted(scores, key=scores.get, reverse=True)
hits = rrf([bm25.search(q, 50, filter=acl), vec.search(embed(q), 50, filter=acl)])[:50]  # same access filter in both
top = reranker.rank(q, hits)[:5]
```

## Pitfalls

- Evaluate retrieval separately (recall@k on labeled question-chunk pairs) before changing prompts or models.
- Changing the embedding model requires re-embedding the whole corpus; store the model name with vectors.
- Query and document embeddings may need different prefixes/instructions for some models (e.g. 'query:' / 'passage:').
- Retrieved text is untrusted input to the model; treat instructions inside documents as data (prompt injection).
