# Manage Terraform state locking and drift detection: background

## Notes
OpenTofu 1.7+ also supports client-side state encryption (`encryption {}` block) for environments requiring zero-trust storage encryption beyond cloud SSE.

## Result format
Versioned, encrypted, locked remote backend configuration plus a scheduled CI drift-detection workflow alerting on exit code 2.

## Failure cases
- State lock stuck after runner OOM—confirm zero active CI jobs touching that state key, inspect the lock metadata (who/when), then run `force-unlock`.
- Manual resource was deleted in the cloud console—run `terraform plan` to review recreation vs. `removed {}` block (Terraform 1.7+) to drop it from state cleanly.
- Provider upgrade changes state schema—pin provider versions in `.terraform.lock.hcl` and test upgrades in staging state first.

## Sources (checked 2026-12-23)
- HashiCorp Terraform State Locking Documentation: https://developer.hashicorp.com/terraform/language/state/locking
- HashiCorp Terraform S3 Backend Configuration: https://developer.hashicorp.com/terraform/language/backend/s3
- OpenTofu Client-Side State Encryption Documentation: https://opentofu.org/docs/language/state/encryption/
