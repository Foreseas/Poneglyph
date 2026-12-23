---
name: use-dotnet-dependency-injection-lifetimes
description: "Use this when registering services in Microsoft.Extensions.DependencyInjection and seeing captive dependencies, disposed object errors, or scoped services used from singletons. Covers singleton/scoped/transient rules, ValidateScopes and ValidateOnBuild, IServiceScopeFactory in background services, keyed services (.NET 8), and disposal."
metadata:
  version: "1.0.0"
  tags: "dotnet-di, dependency-injection, service-lifetimes, captive-dependency, scoped, iservicescopefactory, csharp"
  example-task: "Our singleton cache service injects a scoped DbContext and we get ObjectDisposedException and stale data. Fix the registrations."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use dotnet dependency injection lifetimes

## Decision table

| Situation | Do |
| --- | --- |
| Singleton needs scoped service | inject IServiceScopeFactory and create a scope per operation |
| Catch mistakes early | ValidateScopes and ValidateOnBuild (on by default in Development) |
| Hosted/background services | singleton; create scopes inside ExecuteAsync loops |
| Several implementations of one interface | keyed services ([FromKeyedServices("x")]) in .NET 8+ |

## Commands and code

```csharp
builder.Host.UseDefaultServiceProvider(o => { o.ValidateScopes = true; o.ValidateOnBuild = true; });
public sealed class Cache(IServiceScopeFactory scopes) {
    public async Task RefreshAsync(CancellationToken ct) {
        await using var scope = scopes.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDb>();
        // ...
    }
}
```

## Pitfalls

- Transient IDisposable services resolved from the root provider are kept until the app shuts down (memory leak).
- Resolving scoped services from the root provider in production silently makes them singletons when scope validation is off.
- Do not call BuildServiceProvider() inside ConfigureServices; it creates a second container with duplicate singletons.
- Constructor work in singletons runs at first resolve, possibly on a request thread; keep constructors cheap.
