---
name: audit-dependency-licenses-and-sboms
description: "use this when generating Software Bill of Materials (CycloneDX or SPDX SBOMs) and auditing third-party transitive dependency licenses in a software repo or container image: extracting full dependency trees, classifying permissive vs weak/strong copyleft and unknown licenses, generating third-party notice files and enforcing CI license-policy gates. Not for choosing your own project's license."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "security, sbom, licenses, compliance, dependencies, ci"
  example-task: "Generate a CycloneDX SBOM for a Node + Python monorepo, flag all GPL/AGPL or unknown transitive licenses and wire a CI policy check."
---
# Audit dependency licenses and SBOMs

## When to use / not
- Use for producing SBOMs and verifying third-party dependency license compliance across direct and transitive packages.
- Not for selecting an open-source license for your own repository (see choose-open-source-licenses-for-projects) or formal legal opinions on copyleft linking.

## Steps
1. **Generate SBOMs from locked dependency graphs and built artifacts**: run Syft, `cdxgen`, `cargo-cyclonedx` or `pip-audit`/Trivy against lockfiles (`package-lock.json`, `uv.lock`, `Cargo.lock`) — for Go, use the resolved build list (`go list -m -json all` / `go version -m <binary>`) since `go.sum` is only a checksum database — and verify SPDX license choices and third-party notices against actually shipped artifacts.
2. **Normalize license identifiers to SPDX expressions**: map legacy strings (`MIT License`, `Apache 2`) to canonical SPDX IDs (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `MPL-2.0`, `LGPL-3.0-only`, `GPL-3.0-or-later`, `AGPL-3.0-only`).
3. **Classify packages into explicit policy buckets**: **Allow** (permissive: MIT, Apache-2.0, BSD, ISC), **Review** (weak copyleft: MPL-2.0, LGPL; dual-licensed; custom), **Block/Escalate** (strong copyleft: GPL/AGPL for proprietary distribution; source-available/non-commercial; `NOASSERTION` / unknown).
4. **Resolve every `UNKNOWN` or `NOASSERTION` entry manually**: inspect the package's `LICENSE` file or repository before whitelisting — missing metadata does NOT mean public domain.
5. **Automate third-party attribution notices**: generate a `THIRD_PARTY_NOTICES.txt` bundle from the SBOM during release builds to satisfy MIT/BSD/Apache-2.0 notice obligations cleanly.
6. **Separate build/dev tools from shipped runtime artifacts**: audit both, but apply stricter distribution policies to bundled runtime/container dependencies than to isolated CI-only linters.
7. **Gate CI on policy violations and archive release SBOMs**: fail builds on newly introduced unapproved licenses and attach the signed CycloneDX/SPDX JSON to every release artifact.

## Pitfalls
- Auditing only direct dependencies in `package.json` or `pyproject.toml` and missing a transitive AGPL or non-commercial sub-dependency.
- Treating `UNLICENSED` or missing license fields as safe to ship commercially.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
