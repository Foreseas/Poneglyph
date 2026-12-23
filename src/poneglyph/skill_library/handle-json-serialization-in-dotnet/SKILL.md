---
name: handle-json-serialization-in-dotnet
description: "Use this when serializing JSON in .NET with System.Text.Json (and migrating from Newtonsoft.Json). Covers naming policies, case-insensitive reading, enums as strings, polymorphism with [JsonDerivedType], reference loops, source generation for AOT, number handling, and unknown member handling."
metadata:
  version: "1.0.1"
  tags: "system-text-json, json-serialization, newtonsoft, polymorphism, source-generation, dotnet, csharp"
  example-task: "Migrating our API from Newtonsoft.Json to System.Text.Json broke enum strings, polymorphic payloads and camelCase reading in a client library. Fix the settings."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle json serialization in dotnet

## Decision table

| Situation | Do |
| --- | --- |
| Web defaults (camelCase, case-insensitive, numbers from strings) | JsonSerializerDefaults.Web / JsonSerializerOptions.Web (.NET 9) |
| Enums as strings | JsonStringEnumConverter (generic version for AOT) |
| Polymorphic types | [JsonPolymorphic] + [JsonDerivedType(typeof(Card), "card")] (.NET 7+) |
| Trimming/AOT or hot paths | JsonSerializerContext source generation |

## Commands and code

```csharp
var opts = new JsonSerializerOptions(JsonSerializerDefaults.Web) {
    Converters = { new JsonStringEnumConverter(allowIntegerValues: false) },
    UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow  // .NET 8+, reject unknown fields
};
[JsonPolymorphic(TypeDiscriminatorPropertyName = "type")]
[JsonDerivedType(typeof(CardPayment), "card")]
public abstract record Payment;
```

## Pitfalls

- Create JsonSerializerOptions once and reuse; creating per call discards metadata caches and is slow.
- System.Text.Json does not serialize fields or non-public setters by default; Newtonsoft did with settings.
- Reference loops throw by default; use ReferenceHandler.IgnoreCycles or DTOs.
- Type discriminator must come first in the JSON object unless AllowOutOfOrderMetadataProperties (.NET 9) is set.
