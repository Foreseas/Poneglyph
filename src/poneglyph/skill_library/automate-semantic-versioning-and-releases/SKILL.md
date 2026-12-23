---
name: automate-semantic-versioning-and-releases
description: "Use this when a project needs consistent version numbers, changelogs and release tags. Covers SemVer rules incl. 0.x, Conventional Commits, tools (release-please, semantic-release, changesets), pre-releases, tagging from CI, and what counts as breaking."
metadata:
  version: "1.0.1"
  tags: "semver, release-automation, conventional-commits, changelog, release-please, changesets, versioning"
  example-task: "We publish an npm library and version by hand; changelogs are missing and we shipped a breaking change as a patch. Automate releases."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Automate semantic versioning and releases

## Decision table

| Situation | Do |
| --- | --- |
| Single package, commit discipline OK | release-please or semantic-release from Conventional Commits |
| Monorepo with many packages | changesets (author picks bump per PR) |
| Pre-1.0 | 0.MINOR may break; tell users; move to 1.0 once the API is stable |
| Pre-releases | -rc.N tags published to a separate dist-tag (next) |

## Commands and code

```text
feat(api): add pagination        -> minor
fix: handle empty list           -> patch
feat!: remove v1 endpoints        -> major
BREAKING CHANGE: footer          -> major
npm publish --tag next            # for 2.0.0-rc.1
```

## Pitfalls

- Removing or renaming exports, raising the minimum runtime version and changing defaults are breaking changes.
- semantic-release needs full git history and tags in CI (fetch-depth: 0).
- With squash merges the squash commit message is what release tools read; it must keep the conventional type and any '!' or BREAKING CHANGE footer, or the bump is lost.
- Never move or reuse a published tag or version; publish a new one.
