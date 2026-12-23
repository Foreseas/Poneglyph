---
name: use-nullable-reference-types-in-csharp
description: "Use this when enabling or working with C# nullable reference types (NRT) in a codebase. Covers gradual enablement per file or project, warnings as errors, attributes like [NotNullWhen] and [MemberNotNull], the null-forgiving operator misuse, EF Core and JSON interplay, and required members (C# 11)."
metadata:
  version: "1.0.0"
  tags: "nullable-reference-types, csharp, nrt, null-safety, required-members, static-analysis, dotnet"
  example-task: "Enable nullable reference types in our 200-project solution without drowning in thousands of warnings or sprinkling ! everywhere."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use nullable reference types in csharp

## Decision table

| Situation | Do |
| --- | --- |
| Large legacy codebase | enable per project (or #nullable enable per file) starting with leaf libraries |
| Treat new warnings as errors | <WarningsAsErrors>nullable</WarningsAsErrors> once a project is clean |
| Try-pattern methods | [NotNullWhen(true)] out parameters |
| Must-set properties for DTOs | required modifier (C# 11) instead of = null! |

## Commands and code

```xml
<PropertyGroup>
  <Nullable>enable</Nullable>
  <WarningsAsErrors>nullable</WarningsAsErrors>
</PropertyGroup>
<!-- C#: public bool TryGet(string k, [NotNullWhen(true)] out User? u) -->
<!-- public required string Email { get; init; } -->
```

## Pitfalls

- NRT is compile-time only; JSON deserializers and reflection can still assign null to non-nullable properties (System.Text.Json respects nullable annotations only with RespectNullableAnnotations in .NET 9+).
- The ! operator hides bugs; each use should have a reason.
- EF Core infers column nullability from NRT; enabling it can change migrations.
- Public library APIs change contracts when annotated; review before shipping.
