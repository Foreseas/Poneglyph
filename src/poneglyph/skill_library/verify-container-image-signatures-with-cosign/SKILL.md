---
name: verify-container-image-signatures-with-cosign
description: "use this when signing OCI container images and attestations in CI and verifying them before deployment using Sigstore Cosign: signing immutable `@sha256:` image digests with keyless OIDC (Fulcio + Rekor) or KMS keys, attaching SBOM/SLSA provenance attestations and enforcing digest-pinned signature verification in deployment pipelines or Kubernetes admission controllers (Kyverno/Policy Controller). Not for general Dockerfile linting."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "security, containers, cosign, sigstore, supply-chain, devops"
  example-task: "Configure GitHub Actions OIDC keyless Cosign signing for a container image and verify the exact certificate identity and issuer before deploying."
---
# Verify container image signatures with Cosign

## When to use / not
- Use for cryptographically signing container images in CI and enforcing signature/identity verification before running them.
- Not for general supply-chain overview across source repos (see secure-software-supply-chain) or auditing package licenses alone (see audit-dependency-licenses-and-sboms).

## Steps
1. **Always sign and verify by immutable digest (`@sha256:...`), NEVER by mutable tag (`:latest` / `:v1`)**: tags can be silently reassigned in a registry after signing.
2. **Choose keyless OIDC signing (recommended in modern CI) or KMS-backed keys**: in GitHub Actions / GitLab CI, grant `id-token: write` and run `cosign sign --yes ghcr.io/org/app@sha256:...` so Fulcio issues a short-lived cert tied to the exact workflow identity and logs it in Rekor — no long-lived private key to leak.
3. **Pin BOTH certificate identity AND OIDC issuer tightly when verifying**: prefer exact `--certificate-identity` when a single ref is expected, or escape literal dots and restrict the ref pattern in `--certificate-identity-regexp='^https://github\.com/org/repo/\.github/workflows/release\.yml@refs/tags/v[0-9]+\.[0-9]+\.[0-9]+$'` plus exact `--certificate-oidc-issuer='https://token.actions.githubusercontent.com'`.
4. **Attach and validate SBOM or SLSA provenance attestations**: attach with `cosign attest --predicate sbom.cdx.json --type cyclonedx image@sha256:...`, then verify with `cosign verify-attestation --type cyclonedx ...` AND validate the decoded payload's subject digest, predicateType and policy content (signature verification alone does not enforce predicate contents).
5. **Enforce verification at deployment or cluster admission**: gate `deploy` jobs on `cosign verify`, or enforce in Kubernetes via Kyverno `verifyImages` / Sigstore Policy Controller (start in `Audit` mode first, then switch to `Enforce` with digest mutation enabled).
6. **Use private/air-gapped trust roots when required**: for internal registries without public Rekor access, use KMS/Vault keys (`cosign sign --key awskms://... --tlog-upload=false`) and distribute the public key securely.
7. **Test negative cases**: confirm an unsigned image, a modified layer digest or an image signed by a different repo/branch is actively rejected.

## Pitfalls
- Calling `cosign verify` with a wildcard `--certificate-identity-regexp='.*'`, letting any attacker with a GitHub account pass verification.
- Signing the tag in CI while deploying `:latest` in Kubernetes without mutating tags to verified digests.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
