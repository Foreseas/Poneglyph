---
name: handle-signals-and-pid1-in-containers
description: "Use this when containers take 10-30 seconds to stop, ignore SIGTERM, leave zombie processes, or lose work on shutdown. Covers PID 1 signal semantics, exec-form entrypoints, exec in shell scripts, tini/dumb-init, Docker --init, stop timeouts, and shareProcessNamespace."
metadata:
  version: "1.0.1"
  tags: "pid1, sigterm, tini, docker-init, zombie-processes, entrypoint, graceful-shutdown"
  example-task: "Our container always gets SIGKILLed after 30s on deploy; the entrypoint is a bash script that starts the app. Fix shutdown."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle signals and pid1 in containers

## Decision table

| Situation | Do |
| --- | --- |
| Entrypoint shell script | end with exec "$@" or exec app so the app becomes PID 1 |
| App spawns children or does not reap | tini as entrypoint, or docker run --init |
| Need longer drain | terminationGracePeriodSeconds / docker stop -t, with preStop for LB deregistration; preStop time counts against the grace period |
| Using npm start or similar wrappers | run node directly; wrappers may not forward signals |

## Commands and code

```dockerfile
ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]
CMD ["node", "server.js"]
# entrypoint.sh
#!/bin/sh
set -e
./migrate-config.sh
exec "$@"
```

## Pitfalls

- PID 1 in Linux has no default signal handlers: if the app does not handle SIGTERM explicitly, it is ignored.
- Without exec, the shell is PID 1 and the app never sees SIGTERM.
- Zombies accumulate when PID 1 does not reap children; a long-running container eventually hits PID limits.
- STOPSIGNAL in the Dockerfile changes which signal docker stop sends; some servers (nginx) expect SIGQUIT for graceful stop.
