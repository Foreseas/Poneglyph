# Verify container image signatures with Cosign: background

## Notes
Keyless Cosign signing binds each container digest cryptographically to the exact CI workflow file, git ref and OIDC issuer that built it.

## Result format
CI signing snippet (GitHub Actions OIDC), strict `cosign verify` command, attestation command and Kyverno/deployment enforcement policy.

## Failure cases
- Registry does not support OCI Referrers API cleanly: verify Cosign version and registry compatibility (GHCR, ECR, GAR, ACR, Harbor support OCI artifacts/referrers; fallback to `COSIGN_REPOSITORY` sidecar repo if needed).
- Emergency hotfix fails admission policy because manual laptop build is unsigned: route hotfixes through the fast CI release workflow rather than disabling cluster-wide signature enforcement.

## Sources (checked 2026-12-20)
- Sigstore Cosign Documentation, Keyless Signing & Verification (docs.sigstore.dev/cosign)
- Kyverno Documentation, Verify Image Signatures (kyverno.io/docs/writing-policies/verify-images)
- Primary guidance reference: https://docs.sigstore.dev/about/security/
