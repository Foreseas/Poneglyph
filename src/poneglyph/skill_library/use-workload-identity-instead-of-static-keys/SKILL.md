---
name: use-workload-identity-instead-of-static-keys
description: "Use this when CI pipelines, pods or VMs use long-lived cloud access keys or service-account JSON files. Covers OIDC federation from GitHub Actions to AWS, GCP and Azure, trust-policy conditions on sub and aud claims, Kubernetes IRSA and Workload Identity, and removing the old keys."
metadata:
  version: "1.0.1"
  tags: "workload-identity, oidc, github-actions-oidc, irsa, federation, keyless, cloud-credentials"
  example-task: "Replace the AWS_ACCESS_KEY_ID secret in our GitHub Actions deploy workflow with OIDC federation, restricted to the main branch of our repo."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use workload identity instead of static keys

## Decision table

| Situation | Do |
| --- | --- |
| GitHub Actions to AWS | OIDC provider token.actions.githubusercontent.com, role trust with aud sts.amazonaws.com and sub repo:org/repo:ref:refs/heads/main |
| GitHub to GCP | Workload Identity Federation pool with attribute condition on assertion.repository |
| Pods on EKS/GKE/AKS | IRSA or EKS Pod Identity / GKE Workload Identity / Azure workload identity |
| Third-party SaaS needing access | role with external ID or their OIDC, never a user access key |

## Commands and code

```yaml
permissions:
  id-token: write
  contents: read
steps:
  - uses: aws-actions/configure-aws-credentials@v4
    with:
      role-to-assume: arn:aws:iam::111122223333:role/deploy
      aws-region: eu-central-1
# trust policy condition:
# "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
#   "token.actions.githubusercontent.com:sub": "repo:org/repo:ref:refs/heads/main"}
# prefer immutable sub claims (owner and repository IDs) so a renamed or recreated repo cannot match
```

## Pitfalls

- A trust policy without a sub condition (or with StringLike repo:org/*) lets any repo in the org, or any org, assume the role.
- Environment-protected jobs have sub repo:org/repo:environment:prod, not the ref form; match what the job actually emits.
- pull_request_target and fork PRs must never get id-token: write for deploy roles.
- After migrating, delete the old access keys and check CloudTrail for their use.
