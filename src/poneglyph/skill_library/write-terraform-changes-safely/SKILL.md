---
name: write-terraform-changes-safely
description: "Use this when changing infrastructure with Terraform or OpenTofu in a team. Covers remote state with locking, reading plans for replace actions, prevent_destroy and create_before_destroy, refactoring with moved and import blocks, targeted applies, provider version pinning, and drift."
metadata:
  version: "1.0.1"
  tags: "terraform, opentofu, infrastructure-as-code, terraform-state, moved-block, import-block, plan-review"
  example-task: "Renaming a resource in our Terraform module shows a destroy and recreate of the production database in the plan. Refactor safely and set up guardrails."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write terraform changes safely

## Decision table

| Situation | Do |
| --- | --- |
| Renamed or moved resource | moved { from = ... to = ... } block, plan must show no destroy |
| Existing cloud resource to manage | import block (1.5+) with generated config, then plan to zero diff |
| Critical resources | lifecycle prevent_destroy = true; review plans for replacement-needing changes |
| Team usage | remote backend with locking (S3 + use_lockfile in 1.10+; DynamoDB locking is deprecated), plan in CI, apply from the saved plan |

## Commands and code

```hcl
moved {
  from = aws_db_instance.main
  to   = module.db.aws_db_instance.this
}
import {
  to = aws_s3_bucket.logs
  id = "acme-logs"
}
# terraform plan -generate-config-out=generated.tf
# terraform plan -out=tfplan && terraform show -json tfplan | jq '.resource_changes[] | select(.change.actions | index("delete"))'
```

## Pitfalls

- Changing some attributes (DB engine, subnet group, name) forces replacement; read the plan for -/+ and 'forces replacement'.
- State files contain secrets in plain text; encrypt the backend and restrict access.
- -target applies leave state partially updated; use only for recovery.
- Pin provider versions with ~> constraints and commit .terraform.lock.hcl.
