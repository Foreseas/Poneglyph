---
name: test-aspnetcore-apis-with-webapplicationfactory
description: "Use this when writing integration tests for ASP.NET Core APIs with WebApplicationFactory. Covers replacing services and configuration, test authentication handlers, real databases via Testcontainers, isolating data between tests, minimal hosting Program class access, and parallelization in xUnit."
metadata:
  version: "1.0.1"
  tags: "integration-testing, webapplicationfactory, aspnetcore, xunit, test-auth, testcontainers, dotnet"
  example-task: "Write integration tests for our .NET 8 minimal API that hit real endpoints with an authenticated user and a real PostgreSQL, without touching production config."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Test aspnetcore apis with webapplicationfactory

## Decision table

| Situation | Do |
| --- | --- |
| Host the app in memory | WebApplicationFactory<Program> (add public partial class Program {} for minimal hosting) |
| Swap dependencies | WithWebHostBuilder + ConfigureTestServices to replace registrations |
| Auth | custom AuthenticationHandler scheme registered in tests, default scheme override |
| Database | Testcontainers PostgreSQL per test class/collection, Respawn to reset between tests |

## Commands and code

```csharp
public class ApiTests(WebApplicationFactory<Program> f) : IClassFixture<WebApplicationFactory<Program>> {
  [Fact] public async Task Get_orders_returns_200() {
    var client = f.WithWebHostBuilder(b => b.ConfigureTestServices(s => {
        s.AddAuthentication("Test").AddScheme<AuthenticationSchemeOptions, TestAuthHandler>("Test", _ => { });
        s.RemoveAll<IEmailSender>(); s.AddSingleton<IEmailSender, FakeEmailSender>();
    })).CreateClient();
    (await client.GetAsync("/orders")).EnsureSuccessStatusCode();
  }
}
```

## Pitfalls

- In minimal hosting the factory's ConfigureServices runs after Program.cs registrations; ConfigureTestServices states the override intent explicitly.
- Each WithWebHostBuilder creates a new server; cache clients per configuration for speed.
- Tests sharing one database in parallel collide; use collections or per-test transactions/Respawn.
- Environment defaults to Development in the factory; set UseEnvironment("Testing") to avoid dev-only behavior.
