---
name: log-efficiently-with-dotnet-ilogger
description: "Use this when logging in .NET with ILogger: message templates vs string interpolation, high-performance LoggerMessage source generators, scopes, log levels and filtering via configuration, structured sinks (Serilog, OpenTelemetry), and avoiding sensitive data."
metadata:
  version: "1.0.0"
  tags: "ilogger, dotnet-logging, structured-logging, loggermessage, serilog, log-levels, csharp"
  example-task: "Our .NET services log with $\"...\" interpolation everywhere, debug logs cost CPU even when disabled, and Seq shows no structured properties. Fix logging."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Log efficiently with dotnet ilogger

## Decision table

| Situation | Do |
| --- | --- |
| Normal log calls | message templates with named placeholders: LogInformation("Order {OrderId} paid", id) |
| Hot paths | [LoggerMessage] source-generated methods (no allocation when disabled) |
| Per-request context | BeginScope with a dictionary (and IncludeScopes in console/OTel) |
| Levels per namespace | Logging:LogLevel in appsettings, e.g. Microsoft.EntityFrameworkCore: Warning |

## Commands and code

```csharp
public static partial class Log {
    [LoggerMessage(EventId = 1001, Level = LogLevel.Information, Message = "Order {OrderId} paid in {ElapsedMs} ms")]
    public static partial void OrderPaid(this ILogger logger, long orderId, long elapsedMs);
}
logger.OrderPaid(order.Id, sw.ElapsedMilliseconds);
using (logger.BeginScope(new Dictionary<string, object> { ["TenantId"] = tenant })) { ... }
```

## Pitfalls

- Interpolated strings lose structured properties and allocate even when the level is disabled.
- Placeholder names should be PascalCase and consistent across services for querying.
- Logging exceptions: pass the exception as the first argument, not ex.Message in the template.
- EF Core sensitive data logging leaks parameter values; never enable it in production.
