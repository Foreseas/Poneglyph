---
name: avoid-async-pitfalls-in-dotnet
description: "Use this when C# code uses async/await and shows deadlocks, thread pool starvation, unobserved exceptions or crashes. Covers sync-over-async (.Result, .Wait()), async void, ConfigureAwait, ValueTask rules, fire-and-forget, Task.Run in ASP.NET Core, and diagnosing starvation with dotnet-counters."
metadata:
  version: "1.0.0"
  tags: "dotnet-async, async-await, sync-over-async, async-void, configureawait, thread-pool-starvation, csharp"
  example-task: "Our ASP.NET Core API stalls under load; code calls httpClient.GetAsync(url).Result in several services and has async void event handlers. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Avoid async pitfalls in dotnet

## Decision table

| Situation | Do |
| --- | --- |
| Blocking on tasks (.Result, .Wait(), GetAwaiter().GetResult()) | make the call chain async all the way |
| async void | only for event handlers; elsewhere return Task so exceptions are observed |
| Library code | ConfigureAwait(false); ASP.NET Core has no sync context, but UI and old ASP.NET do |
| Background fire-and-forget | queue to a hosted service/Channel, not Task.Run without awaiting |

## Commands and code

```csharp
// bad: var s = client.GetStringAsync(url).Result;
var s = await client.GetStringAsync(url, ct);
public async Task HandleAsync(CancellationToken ct) { ... }  // not async void
// ValueTask: await exactly once; never await twice or use .Result before completion
// diagnose: dotnet-counters monitor -p <pid> System.Runtime  (ThreadPool Queue Length rising)
```

## Pitfalls

- Sync-over-async in WinForms/WPF/old ASP.NET deadlocks on the captured context; in ASP.NET Core it starves the thread pool instead.
- An exception in async void crashes the process.
- Task.Run in request handlers just moves work to another pool thread; it adds overhead without scaling.
- Forgetting to pass CancellationToken keeps work running after clients disconnect.
