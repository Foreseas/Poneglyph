# Manage Roblox packages with Wally: background

## Notes
Wally is inspired by Cargo and npm. Package names use lowercase letters, numbers and dashes. Realms: server packages should not be replicated; shared packages can be used anywhere. Publishing needs a license field (SPDX expression) for public registries; wally login stores a token, and tokens must never be committed.

## Rojo mapping (fragment under `tree`)
Include the `ServerScriptService` branch only if `wally install` created a `ServerPackages` folder.

```json
{
  "ReplicatedStorage": {
    "$className": "ReplicatedStorage",
    "Packages": { "$path": "Packages" }
  },
  "ServerScriptService": {
    "$className": "ServerScriptService",
    "ServerPackages": { "$path": "ServerPackages" }
  }
}
```

```lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")
return require(ReplicatedStorage.Packages.Promise)
```

## Result format
wally.toml with dependencies, committed wally.lock, Packages folders mapped in default.project.json, and require paths that work in Studio.

## Failure cases
- Infinite yield or missing module on require: Packages not mapped.
- Teammate gets newer minor version: lockfile missing or ignored.
- Server package visible to clients: wrong realm or mapping.

## Sources
- Wally README, manifest and lockfile format: https://github.com/UpliftGames/wally
- Roblox Creator Docs, External tools: https://create.roblox.com/docs/projects/external-tools
- Wally package index: https://wally.run/
- Rokit add command source: https://github.com/rojo-rbx/rokit/blob/main/src/cli/add.rs
