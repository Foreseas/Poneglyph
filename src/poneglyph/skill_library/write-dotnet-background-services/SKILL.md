---
name: write-dotnet-background-services
description: "Use this when writing hosted services or BackgroundService workers in .NET. Covers exceptions in ExecuteAsync stopping the host (.NET 6+ default), scoped dependencies, graceful shutdown timeouts, PeriodicTimer loops, startup blocking, and queue-based processing with Channels."
metadata:
  version: "1.0.1"
  tags: "backgroundservice, hosted-services, dotnet-worker, periodictimer, channels, graceful-shutdown, csharp"
  example-task: "Our BackgroundService crashed the whole web app after a transient DB error, and on shutdown in-flight jobs are cut. Rewrite it robustly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write dotnet background services

## Decision table

| Situation | Do |
| --- | --- |
| Periodic work | PeriodicTimer loop with try/catch per iteration |
| Unhandled exception behavior | catch per iteration; BackgroundServiceExceptionBehavior.StopHost is the default since .NET 6 |
| Scoped dependencies | create a scope per iteration |
| Shutdown | honor stoppingToken; raise HostOptions.ShutdownTimeout (default 30s in .NET 6+) if drains take longer |

## Commands and code

```csharp
protected override async Task ExecuteAsync(CancellationToken stoppingToken) {
    using var timer = new PeriodicTimer(TimeSpan.FromMinutes(1));
    while (await timer.WaitForNextTickAsync(stoppingToken)) {
        try {
            await using var scope = scopes.CreateAsyncScope();
            await scope.ServiceProvider.GetRequiredService<Job>().RunAsync(stoppingToken);
        } catch (Exception ex) when (ex is not OperationCanceledException) { log.LogError(ex, "job failed"); }
    }
}
```

## Pitfalls

- Before .NET 10, synchronous work before the first await in ExecuteAsync blocks app startup; .NET 10 runs the whole of ExecuteAsync in the background.
- Catching OperationCanceledException at shutdown and logging it as an error is noise.
- Multiple instances of the app run the same background job; add distributed locking or leader election if it must run once.
- Channel<T> unbounded queues can grow without limit; use bounded channels with a full mode.
