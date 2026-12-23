---
name: write-efficient-ef-core-queries
description: "Use this when Entity Framework Core queries are slow, load too much, run N+1 queries, or evaluate on the client. Covers AsNoTracking, projections with Select, Include vs split queries, cartesian explosion, compiled queries, ExecuteUpdate/ExecuteDelete bulk operations, logging SQL, and pagination."
metadata:
  version: "1.0.1"
  tags: "ef-core, entity-framework, orm, n-plus-one, asnotracking, split-query, dotnet"
  example-task: "Our EF Core order list endpoint takes 4 seconds and the logs show hundreds of queries per request. Optimize the data access."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write efficient ef core queries

## Decision table

| Situation | Do |
| --- | --- |
| Read-only lists | AsNoTracking() and Select into DTOs (only needed columns) |
| Lazy loading N+1 | disable lazy loading proxies, use Include or projection |
| Several collection Includes | AsSplitQuery() to avoid cartesian explosion |
| Bulk update/delete | ExecuteUpdateAsync / ExecuteDeleteAsync (EF Core 7+) instead of loading entities |

## Commands and code

```csharp
var page = await db.Orders.AsNoTracking()
    .Where(o => o.CustomerId == id)
    .OrderByDescending(o => o.CreatedAt).ThenBy(o => o.Id)
    .Select(o => new OrderDto(o.Id, o.Total, o.Lines.Count))
    .Take(50).ToListAsync(ct);
await db.Sessions.Where(s => s.ExpiresAt < now).ExecuteDeleteAsync(ct);
// see SQL: optionsBuilder.LogTo(Console.WriteLine, LogLevel.Information).EnableSensitiveDataLogging() (dev only)
```

## Pitfalls

- Calling ToList() early and filtering in memory loads whole tables.
- Untranslatable expressions throw in EF Core 3+ instead of silently evaluating on the client (the top-level projection may still run on the client); rewrite rather than adding AsEnumerable early.
- ExecuteUpdate bypasses the change tracker and SaveChanges interceptors.
- DbContext is not thread-safe; parallel queries on one context throw.
