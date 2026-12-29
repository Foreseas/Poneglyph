---
name: manage-roblox-packages-with-wally
description: "use this when adding, updating or pinning community packages in a Roblox project with Wally, when required packages are missing in Studio, when teammates get different package versions, or when server-only packages must not replicate (Wally Pakete, Paketmanager Roblox, wally.toml, Packages Ordner fehlt, Abhängigkeiten)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Wally README (GitHub UpliftGames/wally: commands, manifest format, lockfile format) and Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24) External tools (package managers section) were opened; commands, manifest fields, realms, dependency syntax, lockfile role and the Packages mapping in Rojo below were compared with those pages 2026-12-29: Wally README and rokit add.rs on the manifest requirement, and the require pattern in projects/external-tools."
  not-checked: "commands were not run; nothing was installed; package names and versions are examples"
  resources: "references/background.md"
  tags: "roblox, wally, packages, rojo, dependencies, tooling"
  example-task: "Add a promise library with Wally to a Roblox Rojo project so every teammate gets the same version and scripts can require it."
---
# Manage Roblox packages with Wally

## When to use / not
- Projects that use community Luau packages and want reproducible versions.
- Not for roblox-ts projects, which normally use npm packages (@rbxts scope).

## Steps
1. Install Wally, preferably through Rokit so the version is pinned per project. In the project root, run `rokit init` first if no `rokit.toml` exists (without a manifest `rokit add` fails), then `rokit add wally`.
2. Run `wally init` in the same Rojo project root to create `wally.toml`.
3. Fill [package] (name as scope/name, version, realm shared or server, registry) and add dependencies as Alias = "scope/name@version". Versions are SemVer requirements; the default behaves like Cargo or npm with ^.
4. Put server-only packages under [server-dependencies] and development/test packages under [dev-dependencies].
5. Run wally install. It downloads packages into a Packages directory (server dependencies go to ServerPackages).
6. Map the folders in default.project.json, e.g. ReplicatedStorage.Packages = { "$path": "Packages" } and ServerScriptService.ServerPackages = { "$path": "ServerPackages" } only if that folder exists.
7. Require packages like ModuleScripts: `local ReplicatedStorage = game:GetService("ReplicatedStorage")` and then `local Promise = require(ReplicatedStorage.Packages.Promise)`.
8. Commit wally.toml and wally.lock. The lockfile records exact versions so everyone gets the same versions; update with wally update.

## Example wally.toml
```toml
[package]
name = "my-scope/my-game"
version = "0.1.0"
registry = "https://github.com/UpliftGames/wally-index"
realm = "shared"

[dependencies]
Promise = "evaera/promise@4"

[server-dependencies]
# server-only packages go here

[dev-dependencies]
# test frameworks go here
```

## Pitfalls
- Forgetting to map Packages in default.project.json: require fails because the folder never appears in Studio.
- Not committing wally.lock leads to different resolved versions.
- Putting server-only code in shared Packages exposes it to clients through ReplicatedStorage.
- Editing wally.lock by hand; it is written by the tool.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
