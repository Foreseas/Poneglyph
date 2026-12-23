---
name: configure-elasticsearch-index-lifecycle-rollover-and-ilm
description: "use this when setting up Elasticsearch Data Streams and Index Lifecycle Management (ILM) policies to automatically roll over shards at target size/age, move old indices to warm/cold tiers, and delete expired data safely. Not for tuning full-text relevance scoring."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, elasticsearch, ilm, logging, storage"
  example-task: "Create an ILM policy rolling logs at 50 GB primary shard size or 7 days, shrinking to warm, and deleting after 90 days."
---
# Configure Elasticsearch index lifecycle rollover and ILM policies

## When to use / not
- Time-series logs, metrics, or events in Elasticsearch are filling disks or creating thousands of tiny oversharded daily indices.
- You are managing mutable entity indices with frequent in-place updates/deletes by document ID (use standard indices, not append-only data streams).

## Steps
1. Define an ILM policy (`PUT _ilm/policy/logs-90d`) using a valid single value for size-based rollover FIRST (e.g., `max_primary_shard_size: "40gb"`) paired with a time cap (`max_age: "7d"` or `"30d"`) rather than rigid daily indices that create tiny 10 MB shards.
2. Configure lifecycle phases cleanly: `hot` (rollover + high priority), optional `warm` (set `read_only`, `shrink` to 1 shard, `forcemerge` to 1 segment ONLY after writes stop), and `delete` (`min_age: 90d` measured from ROLLOVER time, not creation time!).
3. Attach the ILM policy inside a composable index template (`PUT _index_template/logs-app-template`) with matching `index_patterns: ["logs-app*"]`, `data_stream: {}`, and `index.lifecycle.name: "logs-90d"` so every newly rolled backing index of `logs-app` inherits the policy automatically.
4. Verify live lifecycle progress with `GET logs-app/_ilm/explain` (confirming `phase`, `action`, `step`, and `managed: true`) and test a manual rollover (`POST logs-app/_rollover`) on staging before trusting production retention.
5. Ensure cluster disk watermarks (`low: 85%`, `high: 90%`, `flood_stage: 95%`) have headroom so `shrink`/`forcemerge` operations never stall disks—remember `delete` phase timing starts AFTER rollover completes.

## Pitfalls
- Assuming `delete.min_age: 30d` deletes data 30 days after index creation—ILM measures `min_age` from ROLLOVER timestamp, so a 30d rollover + 30d delete actually retains up to 60 days of data.
- Running `forcemerge` on an active `hot` index that is still receiving writes, which wastes massive I/O and degrades search/indexing.
- Updating an ILM policy expecting indices already in the `delete` phase to change—always check `_ilm/explain` to see which policy version each backing index runs.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
