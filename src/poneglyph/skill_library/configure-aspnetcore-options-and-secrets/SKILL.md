---
name: configure-aspnetcore-options-and-secrets
description: "Use this when configuring ASP.NET Core apps: appsettings layering, environment variables, user secrets, Key Vault, IOptions vs IOptionsSnapshot vs IOptionsMonitor, validation on startup, and avoiding secrets in source. Covers the __ separator, array binding, reload behavior, strict binding of unknown keys and unconvertible values (ErrorOnUnknownConfiguration), GetRequiredSection, settings that silently default to false or 0, and fail-fast errors that never print secret values."
metadata:
  version: "1.0.2"
  tags: "aspnetcore-configuration, ioptions, user-secrets, environment-variables, key-vault, options-validation, dotnet, configuration-binder, fail-fast, startup-validation"
  example-task: "Our ASP.NET Core app keeps connection strings in appsettings.json in git, and misconfigured options only fail at the first request. Fix configuration."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without and 18/20 with the previous version"
  not-checked: "versions and defaults not re-read for this draft"
---

# Configure aspnetcore options and secrets

## Decision table

| Situation | Do |
| --- | --- |
| Local secrets | dotnet user-secrets (Development only) |
| Production secrets | environment variables or Key Vault / secret store provider; never appsettings in git; rotate any secret that was committed |
| Typed settings | services.AddOptions<T>().BindConfiguration("Section").ValidateDataAnnotations().ValidateOnStart() |
| Values that change at runtime | IOptionsMonitor<T> (singleton-safe); IOptionsSnapshot<T> per request (scoped) |

## Commands and code

```csharp
builder.Services.AddOptions<SmtpOptions>()
    .BindConfiguration("Smtp")
    .ValidateDataAnnotations()
    .ValidateOnStart();                       // .NET 8+: AddOptionsWithValidateOnStart<T>()
// strict binding: unknown keys (typos) and unconvertible values throw
var section = builder.Configuration.GetRequiredSection("Payments"); // throws if the section is missing
builder.Services.AddOptions<PaymentOptions>()
    .Bind(section, o => o.ErrorOnUnknownConfiguration = true)
    .ValidateDataAnnotations().ValidateOnStart();
// env var for Smtp:Host => Smtp__Host=mail.example.com
// dotnet user-secrets set "ConnectionStrings:Db" "Host=localhost;..."
```

## Pitfalls

- Environment variables use __ (double underscore) as the section separator; : does not work on all platforms.
- Later providers override earlier ones: appsettings.json < appsettings.{Env}.json < user secrets < env vars < command line.
- IOptions<T> is read once; changes after startup are ignored.
- Binding arrays from env vars needs indexes (Section__Items__0); overrides do not remove extra array items from files.
- Options validation runs when the options object is first created; without ValidateOnStart a bad value fails at first use, hours after deployment.
- The binder silently ignores keys with no matching property (`TimeoutSecond` vs `TimeoutSeconds`). Set `ErrorOnUnknownConfiguration = true`; since .NET 8 it also throws when a value cannot be converted to the property type instead of skipping it.
- `GetSection` returns an empty section for a missing name; use `GetRequiredSection` when the section is mandatory.
- A missing non-nullable `bool` or `int` becomes false or 0 without any error: use `bool?`/`int?` with `[Required]` or an explicit Validate rule.
- Error messages name the key path and the rule, never the value; do not log the bound options object or the raw section.
- ValidateOnStart covers startup only. With reloadable sources either restart on change or validate the new values before they are used.
