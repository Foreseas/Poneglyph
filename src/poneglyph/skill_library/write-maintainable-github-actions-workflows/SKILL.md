---
name: write-maintainable-github-actions-workflows
description: "Use this when authoring or refactoring GitHub Actions workflows: triggers, reusable workflows vs composite actions, matrices, job outputs, environments, expressions and conditionals, and pinning. Covers common mistakes with if conditions, secrets in reusable workflows, and default permissions."
metadata:
  version: "1.0.1"
  tags: "github-actions, workflows, reusable-workflows, composite-actions, matrix, ci-cd, yaml"
  example-task: "We copy the same 80-line build job into 12 repositories. Refactor into reusable workflows and fix our broken if: conditions."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write maintainable github actions workflows

## Decision table

| Situation | Do |
| --- | --- |
| Share whole jobs across repos | reusable workflow (on: workflow_call) with inputs and secrets |
| Share steps | composite action |
| Pass data between jobs | job outputs via $GITHUB_OUTPUT |
| Deploy gates | environments with required reviewers and environment secrets |

## Commands and code

```yaml
on:
  workflow_call:
    inputs: { node-version: { type: string, default: '22' } }
    secrets: { NPM_TOKEN: { required: true } }
permissions: { contents: read }
jobs:
  build:
    runs-on: ubuntu-latest
    outputs: { version: "${{ steps.v.outputs.version }}" }
    steps:
      - id: v
        run: echo "version=$(jq -r .version package.json)" >> "$GITHUB_OUTPUT"
```

## Pitfalls

- if: ${{ always() }} also runs on cancel; use if: ${{ !cancelled() }} for cleanup that should skip on cancel.
- Secrets are not passed to reusable workflows unless declared or secrets: inherit is used.
- set-output and save-state commands are deprecated; write to $GITHUB_OUTPUT and $GITHUB_STATE.
- Pin third-party actions to a full commit SHA; tags can be moved.
