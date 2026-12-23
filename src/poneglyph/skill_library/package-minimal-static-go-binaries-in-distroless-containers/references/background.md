# Package minimal static Go binaries in distroless containers: background

## Notes
To debug a running distroless pod in Kubernetes without adding a shell to production images, use `kubectl debug --image=busybox --target=<container>` ephemeral containers or the `:debug-nonroot` distroless tag in staging only.

## Result format
Multi-stage Dockerfile with digest-pinned builder and `distroless/static-debian12:nonroot`, exec-form entrypoint, verified HTTPS outbound call, and clean CVE scan.

## Failure cases
- Binary crashes on startup with `no such file or directory` even though `/app` exists—CGO was accidentally enabled (`ldd /out/app` shows dynamic glibc dependency); rebuild with `CGO_ENABLED=0` or switch base to `distroless/base-debian12:nonroot`.
- Container needs healthcheck without `curl`—add a tiny `-healthcheck` subcommand flag to the Go binary itself or rely on Kubernetes HTTP/gRPC probes.
- Cross-compiling on Apple Silicon Mac for Linux amd64—use `docker buildx build --platform linux/amd64` with `TARGETARCH` build arg.

## Sources (checked 2026-12-23)
- GoogleContainerTools Distroless Container Images Documentation: https://github.com/GoogleContainerTools/distroless
- Docker Docs Multi-Stage Builds and Go Best Practices: https://docs.docker.com/build/building/multi-stage/
- Kubernetes Debugging Running Pods with Ephemeral Containers: https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/#ephemeral-container
