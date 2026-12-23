---
name: write-small-secure-dockerfiles
description: "Use this when writing or reviewing a Dockerfile for an application image. Covers multi-stage builds, layer ordering for cache hits, .dockerignore, minimal base images (distroless, alpine caveats), BuildKit secret mounts instead of ARG secrets, exec-form CMD, pinning, and image scanning."
metadata:
  version: "1.0.1"
  tags: "dockerfile, multi-stage-build, docker-image, buildkit, distroless, layer-caching, container"
  example-task: "Our Node image is 1.4 GB, rebuilds everything on any code change, and bakes an npm token via ARG. Rewrite the Dockerfile."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write small secure dockerfiles

## Decision table

| Situation | Do |
| --- | --- |
| Compiled or built apps | multi-stage: build stage with toolchain, runtime stage with artifacts only |
| Cache hits | copy lockfiles and install deps before copying source |
| Private registry token | RUN --mount=type=secret (e.g. .npmrc as a secret file), never ARG or ENV |
| Runtime base | distroless or slim; alpine (musl) only if native modules are tested |

## Commands and code

```dockerfile
# syntax=docker/dockerfile:1
FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc npm ci
COPY . .
RUN npm run build && npm prune --omit=dev
FROM gcr.io/distroless/nodejs22-debian12
COPY --from=build /app /app
USER 10001
CMD ["/app/dist/server.js"]
```

## Pitfalls

- ARG and ENV values persist in image history; anyone with the image can read them.
- Missing .dockerignore sends .git, node_modules and .env into the build context and possibly the image.
- Shell-form CMD runs under /bin/sh, which does not forward SIGTERM; use exec form.
- apt-get install without --no-install-recommends and cleanup in the same RUN bloats layers.
