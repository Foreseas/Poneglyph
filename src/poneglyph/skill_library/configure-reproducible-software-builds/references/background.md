# Configure reproducible software builds: background

## Notes
Reproducible builds let independent parties verify that a binary matches a given source commit and build environment—strengthening tampering detection, though repeatability alone does not prove trusted provenance without independent rebuilds and signed attestations.

## Result format
Reproducible build checklist, compiler/tar/Docker flags, `SOURCE_DATE_EPOCH` setup and dual-build `sha256sum` / `diffoscope` verification command.

## Failure cases
- Parallel compilation changes symbol or archive member order: check linker determinism flags (e.g. `ar D` deterministic archives, `-Wl,--build-id=none` or content-based build IDs).
- Generated files embed current build date or git dirty state: derive version/date strictly from git tag and `SOURCE_DATE_EPOCH`, failing release builds if the working tree is dirty.

## Sources (checked 2026-12-20)
- Reproducible Builds Project, SOURCE_DATE_EPOCH & Best Practices (reproducible-builds.org/docs)
- SLSA Supply-Chain Levels for Software Artifacts (slsa.dev)
