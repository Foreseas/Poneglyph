# Configure Elasticsearch index lifecycle rollover and ILM policies: background

## Notes
Elasticsearch Data Streams automatically manage the write-index alias and sequential `.ds-<name>-YYYY.MM.DD-000001` backing indices, eliminating legacy manual alias bootstrapping errors.

## Result format
Active ILM policy (`_ilm/policy`), composable data-stream index template, verified `_ilm/explain` status, and ongoing monitoring for ILM execution delays or error steps (nominal retention is roughly `max_age + delete.min_age`, not a hard guarantee if ILM steps stall).

## Failure cases
- `_ilm/explain` shows `illegal_argument_exception: index.lifecycle.rollover_alias does not point to index`—use a Data Stream instead of manual aliases, or bootstrap the initial `is_write_index: true` alias properly.
- ILM stops progressing with `step: ERROR`—inspect `step_info.reason` in `_ilm/explain`, fix the blocker (often insufficient disk space or unassigned replica), and call `POST <index>/_ilm/retry`.
- Too many small shards exhausting cluster state—raise `max_primary_shard_size` to 30–50 GB and stop forcing midnight daily rollovers on low-volume indices.

## Sources (checked 2026-12-23)
- Elastic Documentation — Index Lifecycle Management (ILM): https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management
- Elastic Documentation — Data Streams: https://www.elastic.co/docs/manage-data/data-store/data-streams
- Elastic Documentation — Size Your Shards: https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards
