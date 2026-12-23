---
name: speed-up-slow-ci-pipelines
description: "Use this when a CI pipeline takes too long and developers wait. Covers measuring where time goes, parallel jobs and test sharding by timing, path filters, cancelling superseded runs, avoiding redundant builds with artifacts, larger runners, and keeping a fast required check."
metadata:
  version: "1.0.1"
  tags: "ci-speed, test-sharding, path-filters, concurrency-groups, ci-optimization, github-actions, pipeline"
  example-task: "Our CI takes 35 minutes per push; PR authors push often. Cut it below 10 minutes without losing coverage."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Speed up slow ci pipelines

## Decision table

| Situation | Do |
| --- | --- |
| Old runs keep going after new pushes | concurrency group per ref with cancel-in-progress |
| Big test suite | shard by recorded timing (pytest-split, jest --shard, playwright --shard), matrix jobs |
| Monorepo | path filters or affected-only builds (nx affected, turbo --filter) |
| Build used by several jobs | build once, upload artifact, download in test jobs |

## Commands and code

```yaml
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}
strategy:
  matrix: { shard: [1, 2, 3, 4] }
steps:
  - run: npx jest --shard=${{ matrix.shard }}/4
```

## Pitfalls

- A workflow skipped by path filters leaves its required checks Pending, while a skipped job counts as success; filter at job level (if:) or use a summary job that always runs.
- Sharding by file count is uneven; shard by duration.
- Cancelling in-progress runs on main can skip deploys; exclude main.
- Fix the slowest tests first; parallelism multiplies cost.
