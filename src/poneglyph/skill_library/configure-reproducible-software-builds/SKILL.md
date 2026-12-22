---
name: configure-reproducible-software-builds
description: "use this when configuring a build pipeline so compiling the same source commit yields bit-for-bit identical binaries, packages or container images across machines: pinning toolchains, lockfiles and base image digests, normalizing timestamps with SOURCE_DATE_EPOCH, stripping nondeterministic build paths, sorting file inputs and verifying hashes with diffoscope. Not for ML training seeds."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "devops, reproducible-builds, security, supply-chain, ci, build-systems"
  example-task: "Make a Go + Docker release build reproducible across two independent CI runners and verify identical SHA-256 digests."
---
# Configure reproducible software builds

## When to use / not
- Use for eliminating build nondeterminism so release artifacts can be independently rebuilt and verified bit-for-bit.
- Not for making machine-learning training runs deterministic (see make-ml-training-reproducible) or writing bug-report minimal examples.

## Steps
1. **Pin every build input immutably**: commit lockfiles with cryptographic hashes (`package-lock.json`, `Cargo.lock`, `go.mod` paired with `go.sum`, `uv.lock`), pin compiler/runtime versions and reference container base images by `@sha256:...` digest rather than mutable tags like `:latest`.
2. **Normalize timestamps with `SOURCE_DATE_EPOCH` where supported**: export `SOURCE_DATE_EPOCH=$(git log -1 --pretty=%ct)` and verify each toolchain/archiver (`tar`, `zip`, Python wheel/container builder) actually honors it—use explicit timestamp flags where a tool ignores `SOURCE_DATE_EPOCH`.
3. **Strip absolute build paths and host metadata**: pass path-remapping flags (Go `-trimpath`, Rust `--remap-path-prefix`, GCC/Clang `-ffile-prefix-map=$PWD=.`), disable embedded build IDs or hostnames, and set `LC_ALL=C` and `TZ=UTC`.
4. **Make archive and directory traversal deterministic**: sort file lists explicitly (`tar --sort=name --mtime="@$SOURCE_DATE_EPOCH" --owner=0 --group=0 --numeric-owner`), and use reproducible compression (`gzip -n` omits filename/timestamp header).
5. **Isolate the build environment**: build inside a clean hermetic container or Nix/Bazel sandbox with network access disabled during the compile phase after dependency fetch.
6. **Verify bit-for-bit equality automatically**: run two builds in different directories/timestamps (or two separate CI jobs) and compare `sha256sum`; when hashes differ, inspect the exact byte delta with `diffoscope`.
7. **Publish build provenance alongside checksums**: record exact commit SHA, builder image digest and `SHA256SUMS` with each release.

## Pitfalls
- Pinning a Docker tag like `python:3.12-slim` without its `@sha256:` digest — upstream rebuilds silently change the base layer.
- Forgetting `gzip -n`, which embeds the current wall-clock timestamp inside every `.tar.gz` header.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
