---
name: migrate-deprecated-roblox-apis
description: "use this when migrating legacy or deprecated Roblox Engine APIs in an existing Luau codebase — replacing wait/spawn/delay/elapsedTime, BodyMovers, Humanoid:LoadAnimation, AnimationController:LoadAnimation, and legacy Chat with supported modern APIs (veraltete APIs ersetzen, Migration, Roblox). Not for creating new games from scratch or rewriting gameplay mechanics."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator-docs Engine API YAML (commit 83b1fed, 2026-12-24): RobloxGlobals.yaml, task.yaml, Humanoid.yaml, AnimationController.yaml, BodyVelocity/BodyGyro/BodyPosition/BodyForce/BodyThrust/BodyAngularVelocity/RocketPropulsion.yaml, Chat.yaml, TextChatService.yaml 2026-12-29: RobloxGlobals wait/spawn timing, task.spawn/defer timing and the RocketPropulsion conversion notes (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp"
  resources: "references/background.md"
  tags: "roblox, luau, migration, deprecated, legacy, maintenance"
  example-task: "Replace deprecated wait/spawn/delay calls, BodyVelocity movers, and Humanoid:LoadAnimation in a legacy round-based Roblox place without changing gameplay behavior."
---
# Migrate deprecated Roblox APIs

## When to use / not
- Use when modernizing scripts that trigger deprecation warnings or rely on throttled legacy Roblox globals, BodyMovers, or legacy animation/chat APIs.
- Not for changing core game mechanics, balancing economies, or migrating from Luau to roblox-ts.

## Steps
1. **Inventory deprecated usage first:** search scripts (or run Selene with `std = "roblox"`) for `wait(`, `spawn(`, `delay(`, `elapsedTime(`, `BodyVelocity`, `BodyGyro`, `BodyPosition`, `BodyForce`, `BodyThrust`, `BodyAngularVelocity`, `RocketPropulsion`, `:LoadAnimation(` on `Humanoid`/`AnimationController`, and legacy `Chat` service references.
2. **Migrate scheduling globals to `task`:** replace `wait` -> `task.wait`, `delay` -> `task.delay`, and `elapsedTime` -> `os.clock` (for relative elapsed intervals). For `spawn`, the reference names `task.spawn` as successor, but `task.spawn` runs the function immediately. `task.defer` waits until the end of the current resumption point in the same frame. Legacy `spawn` waited at least 29 ms, so if code depends on running after the current code, use `task.defer`, and if it needs a later frame, start with `RunService.Heartbeat:Wait()`. The `task` library does not throttle, so retest code that relied on the legacy minimum of 29 ms or more.
3. **Migrate animations to `Animator`:** replace `Humanoid:LoadAnimation` / `AnimationController:LoadAnimation` (both deprecated) and `Humanoid:GetPlayingAnimationTracks` with the child `Animator` instance's methods; create an `Animator` on the server if absent.
4. **Migrate legacy BodyMovers to Mover Constraints:** attach an `Attachment` to the moving `BasePart` and replace `BodyVelocity` -> `LinearVelocity`, `BodyGyro` -> `AlignOrientation`, `BodyPosition` -> `AlignPosition`, `BodyForce`/`BodyThrust` -> `VectorForce`, `BodyAngularVelocity` -> `AngularVelocity`, and `RocketPropulsion` -> `LineForce` to follow the target plus `AlignOrientation` (with `LookAtPosition`) to face it.
5. **Migrate legacy `Chat` to `TextChatService`:** `Chat` is deprecated; move commands to `TextChatCommand`, channels to `TextChannel`, and custom filtering strictly through `TextService:FilterStringAsync` where required outside chat.
6. **Migrate incrementally and test each system:** convert one category per commit, re-check physics tuning (`MaxForce` / attachment frames), and test replication and respawn behavior in Studio.

## Pitfalls
- Mechanical find-and-replace of `wait()` inside tight loops can unmask frame-rate bugs if scripts assumed the legacy yield of at least 29 ms, which throttling and frame rate could lengthen.
- Creating an `Animator` only on the client breaks server-replicated animations; ensure it exists on the server.
- Replacing `BodyVelocity` with `LinearVelocity` without an `Attachment0` produces no movement.

Background, replacement table, code example and sources: [references/background.md](references/background.md).
