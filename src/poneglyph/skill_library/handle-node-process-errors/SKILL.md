---
name: handle-node-process-errors
description: "Use this when Node.js processes crash on unhandled promise rejections, keep running in a broken state after uncaughtException, or lose errors in streams and event emitters. Covers default behavior since Node 15, process-level handlers that log and exit, error events, async error handling in Express, and graceful shutdown."
metadata:
  version: "1.0.1"
  tags: "nodejs, unhandled-rejection, uncaughtexception, error-handling, express, event-emitter, process"
  example-task: "Our Node API dies randomly with 'UnhandledPromiseRejection' and errors in Express async handlers hang requests. Fix error handling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle node process errors

## Decision table

| Situation | Do |
| --- | --- |
| Unhandled rejection | crashes the process by default (Node 15+); fix the missing await/catch, keep crash behavior |
| Process-level handlers | log with context, flush, then exit non-zero; let the supervisor restart |
| Express 4 async handlers | wrap or use express 5 (rejected promises go to error middleware) |
| EventEmitters and streams | always attach 'error' listeners; use stream.pipeline |

## Commands and code

```javascript
process.on('unhandledRejection', (err) => { logger.fatal({ err }, 'unhandledRejection'); process.exitCode = 1; shutdown(); });
process.on('uncaughtException', (err) => { fs.writeSync(2, String(err.stack) + '\n'); process.exit(1); });  // exit() can drop pending async log writes
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
app.get('/x', wrap(async (req, res) => res.json(await svc.get())));
await pipeline(src, transform, dest);  // from 'node:stream/promises'
```

## Pitfalls

- Continuing after uncaughtException leaves the process in an unknown state; exit.
- Fire-and-forget promises (no await, no catch) are the most common source of unhandled rejections; lint no-floating-promises.
- An 'error' event without a listener throws and crashes the process.
- Do not swallow errors in catch blocks without logging or rethrowing.
