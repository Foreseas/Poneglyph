---
name: review-ai-generated-luau-code
description: "use this when reviewing or auditing AI-generated Luau code for a Roblox game before putting it in Studio or committing it — catching client-trust security bugs, deprecated APIs, memory leaks, missing strict types, and hallucinated methods (Code-Review, KI-geschriebenes Luau prüfen, Sicherheitsprüfung, Roblox). Not for runtime profiling or building exploits."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: client-server-boundary, security-tactics, data store best practices and versioning guides, task, Humanoid, Chat and BodyMover references (creator-docs c8bbcdb); luau, selene and StyLua documentation."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally; selene and StyLua were not run"
  resources: "references/background.md"
  tags: "roblox, luau, code-review, security, quality, ai-code"
  example-task: "Review an AI-generated Roblox server shop and combat script for missing RemoteEvent validation, deprecated wait/spawn calls, and leaked PlayerRemoving state."
---
# Review AI-generated Luau code

## When to use / not
- Use when inspecting AI-drafted ModuleScripts, Server Scripts, or LocalScripts before merging or running them in a Roblox place.
- Not for MicroProfiler CPU optimization (use `profile-and-speed-up-a-roblox-game`) or writing automated test suites (use `test-luau-code-for-roblox-games`).
- Never for reviewing, generating, or improving exploits, executors, or anti-moderation bypasses.

## Steps
1. **Verify trust boundaries first:** confirm every `RemoteEvent.OnServerEvent`, `UnreliableRemoteEvent.OnServerEvent`, and `RemoteFunction.OnServerInvoke` validates argument types (`typeof`), ranges, `NaN`/`inf`, cooldowns, distance, and ownership on the server — never trust prices, damage, or positions from the client.
2. **Catch deprecated and hallucinated APIs:** reject `wait`, `spawn`, `delay`, `elapsedTime`, `BodyVelocity`/`BodyGyro`/`BodyPosition`/`BodyForce`, `Humanoid:LoadAnimation`, and legacy `Chat` service; confirm every method/property name exists in current Roblox Engine API docs.
3. **Check lifetime and leak hygiene:** verify per-player tables clear on `Players.PlayerRemoving`, event connections disconnect when owners are destroyed, `DataStoreService` calls wrap in `pcall`, and mutable player data uses `UpdateAsync`. Only transient failures of safely repeatable operations are retried, with capped backoff, in order per key. After an unclear write outcome, read with `DataStoreGetOptions.UseCache = false` before retrying.
4. **Check strict typing and service access:** expect `--!strict`, `game:GetService(...)` instead of `game.Workspace`-style indexing where appropriate, and explicit guards on `FindFirstChild` / `WaitForChild` results.
5. **Check async and error paths:** inspect loops for unbounded `while true` without yield or cancellation, check `pcall` return values, and verify no `loadstring`, external untrusted `require(assetId)`, or hardcoded secrets appear.
6. **Check tool output:** run `selene src` (with `std = "roblox"` in `selene.toml`) and `stylua --check src` (use a StyLua build with Luau support). `luau-analyze path/to/file.luau` takes input files but does not know Roblox globals or engine types, so type-check engine code in Studio's script analysis or with luau-lsp and Roblox definitions. Then test edge cases manually in Studio with multiple clients.

## Pitfalls
- Accepting AI-generated code because it compiles cleanly — hallucinated or client-authoritative logic often passes syntax checks.
- Using `RemoteFunction:InvokeClient` from the server without guarding against a yielding or malicious client hanging the server thread.
- Forgetting `PlayerRemoving` cleanup on cooldown or state maps, causing unbounded server memory growth.

Background, code example and sources: [references/background.md](references/background.md).
