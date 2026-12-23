---
name: dispose-resources-correctly-in-dotnet
description: "Use this when C# code leaks connections, file handles or memory, or disposes objects twice or too early. Covers using declarations, IAsyncDisposable with await using, the dispose pattern for unmanaged resources, ownership rules (who disposes injected services), streams returned from methods, and analyzers CA2000/CA2213."
metadata:
  version: "1.0.1"
  tags: "idisposable, iasyncdisposable, using, resource-management, dotnet, csharp, memory-leak"
  example-task: "Our service runs out of database connections and file handles over time; code returns streams and readers without clear ownership. Fix disposal."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Dispose resources correctly in dotnet

## Decision table

| Situation | Do |
| --- | --- |
| Local disposable | using declaration (using var x = ...) or await using for IAsyncDisposable |
| Objects from DI | the container disposes what it created; never dispose injected services; instances you pass to AddSingleton(obj) are yours to dispose |
| Method returns a disposable (stream, reader) | caller owns and disposes; document it |
| Unmanaged handles | wrap in SafeHandle instead of finalizers |

## Commands and code

```csharp
await using var conn = new NpgsqlConnection(cs);
await conn.OpenAsync(ct);
await using var cmd = new NpgsqlCommand(sql, conn);
await using var reader = await cmd.ExecuteReaderAsync(ct);
// .editorconfig: dotnet_diagnostic.CA2000.severity = warning
//                dotnet_diagnostic.CA2213.severity = warning
```

## Pitfalls

- Disposing an object you did not create (e.g. an injected HttpClient or DbContext) breaks other users.
- A type that only implements IAsyncDisposable cannot be used with plain using (error CS8418); use await using.
- Returning inside a using block with a lazily enumerated IEnumerable disposes the source before enumeration.
- Event subscriptions keep subscribers alive; unsubscribe in Dispose.
