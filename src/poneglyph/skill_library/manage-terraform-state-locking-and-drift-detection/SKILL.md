---
name: manage-terraform-state-locking-and-drift-detection
description: "use this when configuring encrypted remote Terraform/OpenTofu state with concurrency locking and scheduled read-only drift detection so concurrent CI runs never corrupt infrastructure state and out-of-band console edits are caught early. Not for writing initial cloud modules."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, terraform, opentofu, infrastructure-as-code, state-management"
  example-task: "Configure S3/GCS remote state with locking and a nightly read-only `plan -detailed-exitcode` drift alert in CI."
---
# Manage Terraform state locking and drift detection

## When to use / not
- Moving Terraform or OpenTofu from a single laptop to team/CI usage, or catching manual cloud-console changes before they break deploys.
- Authoring cloud-provider resource modules or migrating between completely different IaC engines.

## Steps
1. Store state ONLY in a versioned, encrypted remote backend (e.g., S3 with SSE-KMS + native S3 lockfile `use_lockfile = true` or DynamoDB lock table, GCS with object versioning, or Terraform Cloud)—NEVER commit `terraform.tfstate` to Git (it contains plaintext secrets).
2. Split state by blast radius and lifecycle (e.g., `network/`, `data/`, `app-prod/`) so a routine app change cannot touch core VPC or database state.
3. Restrict state-bucket IAM permissions tightly: read/write on the state file only for the CI deploy role, read-only on the state object for plan/drift jobs—while granting read/create/delete strictly on the `.tflock` lock object when using S3 native locking (`use_lockfile = true`)—and enable bucket versioning + access logging.
4. Run a scheduled nightly read-only drift check in CI using `terraform plan -refresh-only -detailed-exitcode -input=false` (exit code `0` = no drift, `2` = drift detected, `1` = error), alerting on BOTH exit code `2` (drift) and exit code `1` (broken check), and test both CI alert branches explicitly.
5. When drift occurs, inspect whether the console change was an emergency fix to codify in HCL or an unauthorized edit to revert—never run blind `terraform apply` over unexplained drift.
6. If a crashed CI runner leaves a stale state lock, verify NO other apply is running first, then release it cleanly with `terraform force-unlock <LOCK_ID>`.

## Pitfalls
- Running `terraform force-unlock` while another CI pipeline is actually mid-apply, corrupting state and duplicating cloud resources.
- Committing `.tfstate` or `.tfstate.backup` files to Git, exposing database passwords and API keys stored in state attributes.
- Keeping an entire organization's infrastructure in one monolithic state file, making every plan slow and high-risk.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
