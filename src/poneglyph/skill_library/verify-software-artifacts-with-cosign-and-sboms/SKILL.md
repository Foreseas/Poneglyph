---
name: verify-software-artifacts-with-cosign-and-sboms
description: "use this when signing and verifying container images or release binaries with Sigstore Cosign (keyless OIDC or KMS keys) and attaching/inspecting SPDX or CycloneDX SBOM attestations before deploying. Not for OS package manager GPG repo mirrors."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited Sigstore Cosign & attestation docs on 2026-12-23"
  resources: "references/background.md"
  tags: "security, sigstore, cosign, sbom, supply-chain"
  example-task: "Verify a container image's Cosign OIDC signature by digest and inspect its attached SPDX SBOM attestation before production rollout."
---
# Verify software artifacts with Cosign and SBOMs

## When to use / not
- Enforcing artifact provenance and dependency visibility in CI/CD pipelines or verifying upstream container images and releases.
- Not for verifying traditional Debian APT or RPM GPG repository metadata.

## Steps
1. Always reference and verify container images by immutable SHA-256 DIGEST (`registry/app@sha256:...`), never by mutable tags like `:latest` or `:v1`.
2. Decide public vs. private transparency logging BEFORE signing (keyless Sigstore uploads Fulcio certificate metadata to public Rekor—confirm metadata release is approved, or use private Sigstore / KMS keys with `--tlog-upload=false`), then sign the pushed image digest (`cosign sign --yes registry/app@sha256:...`) and generate an SBOM (`syft registry/app@sha256:... -o spdx-json=sbom.spdx.json`).
3. Attach the SBOM as a signed in-toto attestation (`cosign attest --predicate sbom.spdx.json --type spdxjson --yes registry/app@sha256:...`) so the SBOM itself is tamper-evident.
4. Before deploying, pin the EXACT signer identity for the expected release tag (prefer `--certificate-identity 'https://github.com/org/repo/.github/workflows/release.yml@refs/tags/v1.2.3'`, or escape literal dots in any regex) AND `--certificate-oidc-issuer '<OIDC_ISSUER_URL>'` on the exact `registry/app@sha256:...` digest.
5. Fully verify the SBOM attestation with the SAME `--certificate-identity`, `--certificate-oidc-issuer`, and digest (`cosign verify-attestation --type spdxjson --certificate-identity '...' --certificate-oidc-issuer '...' registry/app@sha256:...`) BEFORE decoding and scanning the SPDX predicate (e.g., with Grype/Trivy).
6. Enforce policy automatically at admission time (e.g., Kyverno or Sigstore policy-controller) so unsigned or wrong-identity digests cannot run.

## Pitfalls
- Running `cosign verify` without pinning `--certificate-identity` and `--certificate-oidc-issuer`—any random GitHub user could sign a malicious image with keyless OIDC!
- Signing a mutable `:latest` tag instead of the resolved `@sha256:...` digest (TOCTOU vulnerability).
- Uploading a standalone SBOM file without signing it as an attestation bound to the image digest.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
