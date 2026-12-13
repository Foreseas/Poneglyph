---
name: reindex-search-without-downtime
description: "use this when changing an indexed field type or analyzer in Elasticsearch or OpenSearch. Build a replacement index, replay concurrent updates and deletes, validate results and switch read and write aliases atomically."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "search-reindexing, elasticsearch, opensearch, aliases, mappings, change-data-capture"
  example-task: "Change the catalog analyzer while queries and product updates continue, with a way back."
---

# Reindex search without downtime

## When to use

Use for ordinary indices behind aliases. Handle data streams and lifecycle rollovers separately. Check for clients pinned to a concrete index before promising uninterrupted service.

## Prerequisites

Run requests separately in an authenticated REST console with index creation, read, write and alias privileges. Require `_source`, disk for both generations and, for live writes, an ordered durable change log with stable IDs and routing. Examples use Elasticsearch 9 or compatible OpenSearch APIs.

## Decision table

| Situation | Action |
| --- | --- |
| Read-only source | Refresh, copy and compare at the same fixed boundary. |
| Live writes with replay | Capture changes before baseline, replay after copying and coordinate the write handoff. |
| Live writes without replay | Arrange a durable buffer or a write pause first. An alias swap cannot recover missed changes. |

## Steps / commands

1. Inspect `GET /_alias/catalog`, `GET /catalog-v1/_mapping` and `GET /catalog-v1/_settings`. Preserve alias filters, routing and separate read/write names if present. Serialize alias changes. Example assumes one unfiltered alias.
2. Create an empty target with the complete reviewed schema, shard settings and analyzers. Test tokenization. Record a log position whose earlier writes are fully applied to v1, then refresh v1.

```http
PUT /catalog-v2
{"mappings":{"properties":{"title":{"type":"text","analyzer":"standard","fields":{"raw":{"type":"keyword"}}}}}}
POST /catalog-v2/_analyze
{"field":"title","text":"Blue-green 42"}
POST /catalog-v1/_refresh
POST /_reindex?wait_for_completion=false
{"source":{"index":"catalog-v1"},"dest":{"index":"catalog-v2","op_type":"create"}}
```

3. Poll `GET /_tasks/<task-id>`. Require completion, no top-level error, no failures or unexpected conflicts and no timeout. Inspect rejected documents individually.
4. Replay full after-images and deletes since the recorded position in per-key order. Preserve routing. Once caught up, queue new writes durably, drain in-flight v1 writes and apply through a final barrier. Hold synchronous acknowledgments until their promised durability and visibility are met.
5. Refresh both indices. Compare `_count`, selected IDs, deletes, aggregations and expected query rankings at the barrier. Check shard health and replica allocation. Switch in one request.

```http
POST /_aliases
{"actions":[
  {"remove":{"index":"catalog-v1","alias":"catalog","must_exist":true}},
  {"add":{"index":"catalog-v2","alias":"catalog","is_write_index":true}}
]}
```

6. Inspect acknowledgment and per-action errors. Never target a guessed source generation. Re-read `GET /_alias/catalog`, then drain the queue via the alias in order. Retain the old index and change log for the rollback window.

## Pitfalls

- Reindex copies documents. Pre-create mappings and settings. A concurrent delete can be resurrected by a late baseline write. Finish the baseline before replay.
- An alias spanning both copies can double search hits. `is_write_index` selects one write target and provides no mirroring.

## Result format

Return source and target names, task result, replay positions, alias state and before/after queries. Verify a new write, update and deletion through the normal application path after refresh.

## Failure cases

- If a task disappears, inspect the target before retrying. Rebuild into a fresh generation if completeness is unclear. Avoid hiding conflicts with `conflicts=proceed`.
- If switching times out, inspect actual state before retrying. After new writes, replay them back with a compatible transform and a fresh barrier before swapping back. **Destructive** old-index removal waits until rollback expires.

## Sources

- [Elasticsearch 9 reindex](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-reindex)
- [Elasticsearch alias errors and write indices](https://www.elastic.co/docs/manage-data/data-store/aliases)
- [OpenSearch reindex semantics](https://docs.opensearch.org/latest/api-reference/document-apis/reindex/)
- [OpenSearch alias actions](https://docs.opensearch.org/latest/api-reference/alias/aliases-api/)
- [Analyze tokens](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-analyze)
