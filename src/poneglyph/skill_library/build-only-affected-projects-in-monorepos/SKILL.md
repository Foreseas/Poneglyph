---
name: build-only-affected-projects-in-monorepos
description: "Use this when a monorepo builds and tests everything on every change. Covers dependency-graph aware tools (Nx, Turborepo, Bazel, Pants, Gradle), computing the base commit in CI, remote caching, path filters as a cheap alternative, and keeping correctness when shared configs change."
metadata:
  version: "1.0.1"
  tags: "monorepo, affected-builds, nx, turborepo, bazel, remote-cache, build-graph"
  example-task: "Our JS monorepo has 40 packages and CI runs all tests on every PR. Make CI build and test only what changed, safely."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Build only affected projects in monorepos

## Decision table

| Situation | Do |
| --- | --- |
| JS/TS monorepo | Nx affected or Turborepo --filter=...[origin/main] |
| Polyglot, hermetic builds needed | Bazel or Pants |
| Few projects | CI path filters per project, plus run-everything on changes to shared config |
| Repeated identical work | remote cache (Nx Cloud/self-hosted, Turborepo remote cache, Bazel remote cache) |

## Commands and code

```bash
git fetch origin main --depth=100
npx nx affected -t lint test build --base=origin/main --head=HEAD   # on main itself: base = last successful CI commit
npx turbo run test --filter='...[origin/main]'
# root files (lockfile, tsconfig.base.json, CI config) changed => run all
```

## Pitfalls

- Shallow clones without the base commit make affected detection fall back to everything or nothing; fetch enough history.
- Implicit dependencies (codegen inputs, env vars, global config) must be declared or cached results are wrong.
- Remote caches written from untrusted PR builds can poison main; restrict cache writes.
- Always run the full suite on main periodically to catch graph mistakes.
