# Verify software artifacts with Cosign and SBOMs: background

## Notes
Keyless Sigstore signing records short-lived Fulcio certificates in the public Rekor transparency log; for private/air-gapped repos where metadata must not touch public Rekor, use a private Sigstore instance or KMS-backed keys with `--tlog-upload=false`.

## Result format
Signed image digest, verified Cosign identity check output, and verified SPDX/CycloneDX SBOM attestation.

## Failure cases
- Private repo leaks workflow URL to public Rekor transparency log—switch to KMS-keyed Cosign with private transparency log or `--tlog-upload=false`.
- Verification fails after mirroring image to an internal registry—copy OCI referrers/signatures alongside the image using `cosign copy` or `oras copy`.
- Old Cosign v1 vs v2 bundle format mismatch—pin the exact Cosign CLI major version in CI and admission controllers.

## Sources
- Sigstore Cosign — Verifying Signatures: https://docs.sigstore.dev/cosign/verifying/verify/
- Sigstore Cosign — Verifying In-Toto Attestations & SBOMs: https://docs.sigstore.dev/cosign/verifying/attestation/
