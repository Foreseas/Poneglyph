---
name: write-changelogs
description: "use this when maintaining a changelog for a software project or product: keeping a human-readable list of notable changes per version, categories such as Added, Changed, Fixed, Deprecated, Removed and Security, unreleased section, dates from releases, links to diffs, and deriving entries from commits, tags and pull requests rather than memory. Not for release automation or semantic versioning rules."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "documentation, changelog, releases, versioning, communication, maintenance"
  example-task: "Write changelog entries for version 2.3.0 of a library."
---
# Write changelogs

## Principles (Keep a Changelog)
- Changelogs are for humans, not machines.
- One entry per version; latest first.
- Group changes by type.
- Keep an `Unreleased` section at the top.

## Categories
- **Added** new features
- **Changed** changes in existing functionality
- **Deprecated** soon-to-be removed features
- **Removed** removed features
- **Fixed** bug fixes
- **Security** vulnerability fixes

## Steps
1. Collect changes since last release from `git log <last-tag>..HEAD`, merged PRs and issues.
2. Filter to notable, user-facing changes.
3. Write entries in plain language: what changed and impact.
4. Version heading with date from the tag/release date (ISO `YYYY-MM-DD`).
5. Link versions to diffs (`[2.3.0]: https://…/compare/v2.2.0...v2.3.0`).
6. Note breaking changes clearly and migration steps.
7. Update before release; move Unreleased to the new version.

## Pitfalls
- Commit-dump changelogs.
- Missing dates or wrong dates.
- Omitting breaking changes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
