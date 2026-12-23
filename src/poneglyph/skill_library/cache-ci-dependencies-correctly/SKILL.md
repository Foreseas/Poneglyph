---
name: cache-ci-dependencies-correctly
description: "Use this when CI pipelines are slow from re-downloading dependencies or rebuilding, or caches serve stale or poisoned content. Covers cache keys derived from lockfile contents, restore-keys fallbacks, caching package stores vs node_modules, Docker layer caching with BuildKit cache backends, cache scope across branches, and size limits."
metadata:
  version: "1.0.1"
  tags: "ci-cache, github-actions-cache, lockfile, docker-layer-cache, buildkit, restore-keys, ci-performance"
  example-task: "Our GitHub Actions workflow takes 14 minutes, mostly npm install and docker build. Add correct caching."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Cache ci dependencies correctly

## Decision table

| Situation | Do |
| --- | --- |
| Package managers | cache the download store keyed on lockfile hash (setup-node cache: npm, setup-python cache: pip) |
| Docker builds | buildx with cache-to/cache-from type=gha or registry, mode=max |
| Partial hits | restore-keys prefix fallback, then the tool updates; save under the exact key |
| Untrusted PRs | caches from fork PRs are scoped; never restore caches into release jobs from PR-writable scopes |

## Commands and code

```yaml
- uses: actions/setup-node@v4
  with: { node-version: 22, cache: npm }
- run: npm ci
- uses: docker/build-push-action@v6
  with:
    cache-from: type=gha   # never bake secrets into cached layers: fork PRs can read base-branch caches
    cache-to: type=gha,mode=max
    push: false
```

## Pitfalls

- Caching node_modules across OS or Node versions breaks native modules; cache ~/.npm and run npm ci.
- Keys without the OS and tool version restore incompatible caches.
- GitHub removes cache entries not accessed for 7 days and caps total size per repo (10 GB by default, adjustable); caching huge build outputs evicts useful entries.
- Caches are written from the default branch scope and readable by PRs, so cache poisoning from privileged workflows matters.
