---
name: package-minimal-static-go-binaries-in-distroless-containers
description: "use this when building tiny, hardened multi-stage container images for static Go services using `gcr.io/distroless/static-debian12:nonroot` with CA certs and non-root UID. Not for CGO-dependent binaries requiring full glibc or Python/Node runtimes."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, docker, golang, distroless, containers"
  example-task: "Write a 2-stage Dockerfile compiling a static `CGO_ENABLED=0` Go API binary into `distroless/static-debian12:nonroot`."
---
# Package minimal static Go binaries in distroless containers

## When to use / not
- You want minimal attack surface (no shell, no package manager, ~2–15 MB image) and fast cold starts for a Go service.
- Your Go binary links dynamically via CGO to C libraries (use `distroless/base-debian12:nonroot` or `cc-debian12` instead of `static`).

## Steps
1. Use a 2-stage Dockerfile with a named builder stage using a currently supported Go image (e.g., `FROM --platform=$BUILDPLATFORM golang:1.25-bookworm@sha256:... AS builder`), declare `ARG TARGETARCH` inside that stage, copy `go.mod`/`go.sum` first for layer caching, then copy source.
2. Compile statically for the target architecture: `CGO_ENABLED=0 GOOS=linux GOARCH=${TARGETARCH} go build -trimpath -ldflags='-s -w' -o /out/app ./cmd/server`.
3. Use `FROM gcr.io/distroless/static-debian12:nonroot@sha256:...` as the final runtime stage—it provides a minimal non-root runtime (CA certificates, tzdata, `nonroot` UID 65532, and no shell/package manager).
4. Copy ONLY the compiled binary (`COPY --from=builder --chmod=0555 /out/app /app`), set `USER nonroot:nonroot`, expose a non-privileged port (>1024, e.g., 8080), and use exec-form `ENTRYPOINT ["/app"]` (shell form fails because `/bin/sh` does not exist).
5. Verify the built image starts and connects over HTTPS on every target architecture (e.g., both `amd64` and `arm64`), and scan with `trivy image` to review and track any reported OS or Go stdlib CVEs.

## Pitfalls
- Using shell-form `ENTRYPOINT /app` or `CMD ./app` on a distroless image—there is no `/bin/sh`, so container startup crashes immediately with `exec: /bin/sh: not found`.
- Using `FROM scratch` without copying `ca-certificates.crt` or `tzdata`, causing every outbound HTTPS call to fail with `x509: certificate signed by unknown authority`.
- Binding to privileged port 80/443 as `nonroot` without `CAP_NET_BIND_SERVICE`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
