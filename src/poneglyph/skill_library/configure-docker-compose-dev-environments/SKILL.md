---
name: configure-docker-compose-dev-environments
description: "Use this when local development uses Docker Compose for the app and its dependencies. Covers healthchecks with depends_on condition service_healthy, bind mounts and file watching (compose watch), named volumes for data, profiles, env files precedence, and host networking differences on macOS/Windows."
metadata:
  version: "1.0.1"
  tags: "docker-compose, local-development, healthcheck, depends-on, compose-watch, volumes, dev-environment"
  example-task: "Our compose stack's API starts before Postgres is ready and crashes; file changes do not reload on macOS. Fix the dev setup."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 16/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Configure docker compose dev environments

## Decision table

| Situation | Do |
| --- | --- |
| Wait for dependency readiness | healthcheck on the dependency + depends_on: condition: service_healthy |
| Code reload | compose watch (sync/rebuild actions) or bind mount with polling on macOS/Windows |
| Persistent DB data | named volume; docker compose down -v removes every named volume of the project, not just the DB |
| Optional services | profiles: [debug] and docker compose --profile debug up |

## Commands and code

```yaml
services:
  db:
    image: postgres:16
    environment: { POSTGRES_PASSWORD: dev-only }   # required on first init; POSTGRES_PASSWORD_FILE for shared setups
    healthcheck: { test: ["CMD-SHELL", "pg_isready -U postgres"], interval: 2s, retries: 30 }
    volumes: [dbdata:/var/lib/postgresql/data]
  api:
    build: .
    depends_on: { db: { condition: service_healthy } }
    develop:
      watch: [{ action: sync, path: ./src, target: /app/src }]
volumes: { dbdata: {} }
```

## Pitfalls

- depends_on without a condition only waits for container start, not readiness.
- localhost inside a container is the container; reach the host via host.docker.internal (add extra_hosts host-gateway on Linux).
- The version: key is obsolete in the Compose Specification; it is ignored.
- Bind-mounting node_modules from macOS breaks native binaries; use an anonymous volume for node_modules.
