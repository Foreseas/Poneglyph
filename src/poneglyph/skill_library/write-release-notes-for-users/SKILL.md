---
name: write-release-notes-for-users
description: "use this when announcing product updates, new features, improvements or bug fixes to end users via in-app messages, help centres, email digests or update pages: translating technical commits into user benefits, grouping by impact, highlighting breaking changes or required actions first, adding visuals and links to docs. Not for developer CHANGELOG.md files."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "writing, release-notes, product-updates, customer-communication, changelog, ux"
  example-task: "Turn 18 merged pull requests into clear monthly release notes for non-technical users of a booking app."
---
# Write release notes for users

## When to use / not
- Use for user-facing product update announcements.
- Not for developer repository changelogs (see write-changelogs).

## Steps
1. **Filter commits for user impact**: skip internal refactors, dependency bumps and minor chores unless they change speed, security or behaviour users notice.
2. **Lead with action required & breaking changes** at the very top (what changes, by when, exact steps).
3. **Group by user value**: **New** (features), **Improved** (faster/easier workflows), **Fixed** (bugs users actually saw).
4. **Write benefit first, then how to use it**: "Export invoices as CSV in one click — open **Billing > Export** to download your monthly list" instead of "Added CSV endpoint #412".
5. **Add visuals**: a short GIF or annotated screenshot for major UI changes; include alt text.
6. **Link to help docs** for multi-step features (see write-how-to-guides).
7. **Match audience & cadence**: monthly digest for steady improvements, dedicated notice for big launches; keep each bullet to 1–3 lines.
8. **Verify** every feature is actually live (or behind a stated rollout percentage/plan tier) before publishing.

## Pitfalls
- Publishing raw git commit messages or internal ticket IDs to customers.
- Announcing a feature only available on the highest tier without saying so.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
