---
name: manage-httpclient-lifetimes-in-dotnet
description: "Use this when C# code creates HttpClient instances, sees socket exhaustion, stale DNS, or misconfigured timeouts. Covers IHttpClientFactory with typed clients, a static HttpClient with SocketsHttpHandler.PooledConnectionLifetime, handler lifetime, resilience handlers (Microsoft.Extensions.Http.Resilience), and timeouts and cancellation."
metadata:
  version: "1.0.1"
  tags: "dotnet, httpclient, ihttpclientfactory, socket-exhaustion, sockets-http-handler, resilience, csharp"
  example-task: "Our ASP.NET Core app does using var client = new HttpClient() per request and fails under load with SocketException. Fix HttpClient usage and add retries."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Manage httpclient lifetimes in dotnet

## Decision table

| Situation | Do |
| --- | --- |
| ASP.NET Core / DI apps | AddHttpClient<TClient>() typed clients via IHttpClientFactory; pooled handlers share cookies, so turn cookies off or avoid the factory for per-user cookies |
| Console or library without DI | one static HttpClient with SocketsHttpHandler { PooledConnectionLifetime = 2-15 min } |
| Retries, timeouts, circuit breaker | AddStandardResilienceHandler() (.NET 8+, Polly v8 based) |
| Per-request timeout | CancellationToken with timeout; HttpClient.Timeout is a global cap (default 100s) |

## Commands and code

```csharp
builder.Services.AddHttpClient<GitHubClient>(c => {
    c.BaseAddress = new Uri("https://api.github.com/");
    c.DefaultRequestHeaders.UserAgent.ParseAdd("acme/1.0");
}).AddStandardResilienceHandler();
// no DI:
static readonly HttpClient Http = new(new SocketsHttpHandler { PooledConnectionLifetime = TimeSpan.FromMinutes(5) });
```

## Pitfalls

- Creating and disposing new HttpClient() per request leaves sockets in TIME_WAIT and exhausts ports; disposing factory-created clients is fine.
- HttpClient resolves DNS only when it opens a connection; a static client without PooledConnectionLifetime keeps busy connections on old addresses.
- Typed clients are transient; injecting them into singletons captures one handler forever (captive dependency).
- Retrying POSTs requires idempotency; configure the resilience handler to skip unsafe methods if needed.
