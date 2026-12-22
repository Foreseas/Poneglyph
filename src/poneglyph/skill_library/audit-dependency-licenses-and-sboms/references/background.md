# Audit dependency licenses and SBOMs: background

## Notes
Standardized CycloneDX or SPDX SBOMs serve double duty: they power both automated license-compliance gates and rapid CVE triage when a new zero-day hits.

## Result format
License-policy config (allow/review/deny SPDX lists), CI SBOM-generation commands, exception log and release notice workflow.

## Failure cases
- A dual-licensed package (`MIT OR GPL-2.0-only`) triggers a naive GPL regex check: use an SPDX-expression parser (`cargo-deny`, `license-checker`, ORT, FOSSA) that evaluates `OR` vs `AND` properly.
- Vendor binary ships without lockfiles: scan the built container image or binary with Syft and cross-check vendor legal notices manually.

## Sources (checked 2026-12-20)
- SPDX Specification & License List (spdx.org/licenses)
- OWASP CycloneDX SBOM Standard (cyclonedx.org)
- NTIA / CISA, Minimum Elements for a Software Bill of Materials (cisa.gov/sbom)
