---
name: enforce-branch-protection-and-codeowners-reviews-on-github
description: "use this when configuring GitHub repository rulesets (or branch protection rules) and `.github/CODEOWNERS` so production branches require passing CI checks, code-owner approval, and no force-pushes. Not for writing GitHub Actions YAML workflows."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited GitHub Docs on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, github, git, code-review, security"
  example-task: "Lock down `main` with a GitHub Ruleset requiring CI checks, 1 CODEOWNERS approval, conversation resolution, and blocked force-push."
---
# Enforce branch protection and CODEOWNERS reviews on GitHub

## When to use / not
- A team repository needs guardrails preventing direct pushes, untested merges, or unreviewed changes to sensitive paths (auth, infra, migrations).
- Not when you are working in a throwaway personal scratch repo with no collaborators or deployment pipeline.

## Steps
1. Create `.github/CODEOWNERS` (gitignore-style last-match-wins precedence) assigning GitHub teams (`@org/security-team`, `@org/platform`) rather than single individuals to sensitive paths—including `/.github/CODEOWNERS` itself, `/infra/`, `/db/migrations/`, and `/.github/workflows/`—and verify zero syntax errors in GitHub's file view.
2. Configure a GitHub Repository Ruleset (preferred over legacy Branch Protection Rules) targeting `~DEFAULT_BRANCH` (`main`) in Active mode, blocking branch deletion and force-pushes (`Block force pushes`).
3. Require Pull Requests before merging with: minimum 1–2 approvals, 'Require review from Code Owners', 'Dismiss stale pull request approvals when new commits are pushed', and 'Require conversation resolution before merging'.
4. Require exact Status Checks to pass (`Require status checks to pass` + `Require branches to be up to date before merging` for critical repos): for path-filtered workflows, use an always-running aggregator job (`if: always()`) that explicitly fails if any needed job failed, was cancelled, or was missing rather than treating missing/skipped checks as green.
5. Keep bypass lists tightly restricted (zero casual admin bypasses on production repos, or audit-logged emergency break-glass only) and test by opening a sample PR touching a CODEOWNERS path.

## Pitfalls
- Requiring a GitHub Actions status check whose workflow has a `paths:` filter—when a PR doesn't touch those paths, the workflow never runs and the PR hangs in 'Expected — Waiting for status to be reported' forever.
- Assigning a single person in `CODEOWNERS` instead of a GitHub Team—when that person goes on vacation or leaves, every PR stalls.
- Forgetting that `CODEOWNERS` uses LAST-match-wins (like `.gitignore`), so putting `* @everyone` at the bottom overrides every specific rule above it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
