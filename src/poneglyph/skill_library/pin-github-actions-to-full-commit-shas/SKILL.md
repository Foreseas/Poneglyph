---
name: pin-github-actions-to-full-commit-shas
description: "use this when hardening GitHub Actions workflows against supply-chain tag-hijacking attacks by pinning third-party actions to immutable 40-character commit SHAs with readable version comments. Not for GitLab CI or Jenkins pipelines."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, security, github-actions, ci-cd, supply-chain"
  example-task: "Your workflow uses `actions/checkout@v4` and a third-party deploy action `@v2`; lock both to full commit SHAs without losing update visibility."
---
# Pin GitHub Actions to full commit SHAs

## When to use / not
- Use for all production, release, or secret-bearing GitHub Actions workflows that reference external actions.
- Not for non-GitHub CI systems or local-only composite actions inside the same repository (`./.github/actions/...`).

## Steps
1. Inventory every `uses:` reference across `.github/workflows/*.yml` **and `.yaml`**, nested composite action manifests (`action.yml`/`action.yaml`), and reusable workflows, flagging any mutable branch (`@main`) or tag (`@v4`).
2. **Verify the intended upstream commit** (review release notes, publisher authenticity, and diff) and resolve each tag to its exact **40-character full commit SHA** via GitHub's API or `git ls-remote --tags <repo>` (dereferencing annotated tags with `^{}` to get the commit SHA).
3. Replace `owner/action@v4` with `owner/action@<40-char-sha> # v4.2.2` so humans and automated update bots can still read the semantic version.
4. Set explicit minimal `permissions:` at the workflow or job level (e.g. `contents: read`) so even a compromised action has minimal token scope.
5. Enforce SHA pinning in CI by explicitly enabling a pinning rule (e.g., `zizmor`, `pinact`, or Scorecard/custom lint), restrict allowed actions in repository settings, and **test that a tag-only `uses:` reference fails CI**.

## Pitfalls
- Pinning to a short 7-character SHA prefix — GitHub Actions requires the full 40-character SHA for immutability.
- Pinning an annotated tag object SHA instead of the dereferenced commit SHA, which causes workflow checkout failures.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
