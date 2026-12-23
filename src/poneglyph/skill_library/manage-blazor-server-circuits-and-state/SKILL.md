---
name: manage-blazor-server-circuits-and-state
description: "Use this when running Blazor Server or Interactive Server components in production. Covers circuit lifetime and memory per user, DbContext lifetime problems (use IDbContextFactory), reconnection UI, sticky sessions and Azure SignalR, thread safety with InvokeAsync, and circuit handler limits."
metadata:
  version: "1.0.1"
  tags: "blazor-server, signalr, circuits, dbcontext-factory, state-management, dotnet, scaling"
  example-task: "Our Blazor Server app throws 'A second operation was started on this context' and memory grows with users; behind a load balancer users get disconnected. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Manage blazor server circuits and state

## Decision table

| Situation | Do |
| --- | --- |
| Data access in components | inject IDbContextFactory<T>, create a short-lived context per operation |
| Updating UI from background threads or timers | await InvokeAsync(StateHasChanged) |
| Multiple servers | sticky sessions (ARR affinity) or Azure SignalR Service with ServerStickyMode Required |
| Memory per circuit | keep component state small; configure DisconnectedCircuitMaxRetained and retention period |

## Commands and code

```csharp
builder.Services.AddDbContextFactory<AppDb>(o => o.UseNpgsql(conn));
@inject IDbContextFactory<AppDb> DbFactory
await using var db = await DbFactory.CreateDbContextAsync();
var items = await db.Items.AsNoTracking().ToListAsync();
timer = new Timer(async _ => await InvokeAsync(() => { count++; StateHasChanged(); }), null, 0, 1000);  // dispose timer in Dispose()
```

## Pitfalls

- Scoped services live for the whole circuit (often hours); a scoped DbContext accumulates tracked entities and is used concurrently.
- WebSockets must be enabled on the proxy/load balancer; long-polling fallback is slow.
- Unhandled exceptions in a component terminate the circuit; use ErrorBoundary.
- IHttpContextAccessor is unreliable in interactive components; pass needed values at circuit start.
