---
name: secure-roblox-proximityprompt-clickdetector-dragdetector
description: "use this when securing client-triggerable world interaction instances in Roblox — ProximityPrompt, ClickDetector, and DragDetector — on the server against distance spoofing, rapid spam, unauthorized dragging, and dead/invalid-state triggers (Sicherheit, ProximityPrompt, ClickDetector, DragDetector, PermissionPolicy, Roblox). Not for securing custom RemoteEvents alone or client-only UI buttons."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: scripting/security/client-server-boundary and the ProximityPrompt, ClickDetector, DragDetector and Instance references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally; ordering of hold events and stopping an active drag were not observed"
  resources: "references/background.md"
  tags: "roblox, luau, security, proximityprompt, clickdetector, dragdetector, server"
  example-task: "In Roblox, harden a locked door ProximityPrompt, loot ClickDetector, and puzzle DragDetector with server-side distance, alive, permission, and rate checks."
---
# Secure Roblox ProximityPrompt, ClickDetector, and DragDetector

## When to use / not
- Use whenever a player triggers world gameplay actions via `ProximityPrompt.Triggered`, `ClickDetector.MouseClick` / `RightMouseClick`, or `DragDetector` events (`DragStart`, `DragContinue`, `DragEnd`).
- Not for designing custom `RemoteEvent` schemas alone (see `validate-roblox-remote-events-on-the-server`).
- Never trust client-side `Enabled = false`, UI hiding, or prompt visibility checks as security — treat every triggered callback on the server like an untrusted remote call.

## Steps
1. **Treat interaction events as untrusted client-server boundaries:** Roblox's client-server security docs explicitly note that `ProximityPrompt`, `ClickDetector`, and similar client-triggered events can be abused or spammed just like remotes.
2. **Validate player context on the server:** verify the player has a live `Character` with `Humanoid.Health > 0`, a `HumanoidRootPart`, and any required gameplay state (key, team, phase, round active, item not already claimed).
3. **Re-check distance server-side (with latency tolerance):** compare `(root.Position - targetPart.Position).Magnitude` against `prompt.MaxActivationDistance` (or `clickDetector.MaxActivationDistance`) plus a small buffer tuned for your game (4 studs in the example is only a sample value), and reject positions your server-side movement checks consider implausible. Do not assume the client obeyed the property.
4. **Rate-limit every callback per player and per object (after context checks):** verify alive, distance, lock state and permission first, then track `os.clock()` per `(player, object)`. Treat a missing timestamp as allowed so the first attempt never hits a cooldown. Clear entries on `Players.PlayerRemoving` and when the target is removed.
5. **Lock down `DragDetector` permissions explicitly:** keep `RunLocally = false` so drag events reach the server, set `PermissionPolicy = Enum.DragDetectorPermissionPolicy.Scriptable` and register a server-side `SetPermissionPolicyFunction(function(player, part) ... end)`. On every check, read the current owner and status from server state and validate the clicked part. When ownership changes, end the running drag (for example by disabling the detector, and disregard further input from the previous owner). Use `Nobody` while an object is locked.
6. **Measure holds and guard one-time actions on the server:** time holds on the server, because the client can manipulate `HoldDuration` and hold events have no server distance check. Reserve a one-time claim *before* yielding. Store the claim in server state keyed by the object, refuse a second binding, and hand callers a cleanup function. Release a claim only if the action certainly had no effect.
7. **Guard both click buttons:** run the same server checks in `ClickDetector.MouseClick` and `RightMouseClick`; the server performs none for these events.

## Pitfalls
- Checking distance or permissions only in a `LocalScript` that hides the prompt — server `Triggered` / `MouseClick` handlers still execute if fired directly.
- Leaving `DragDetector.PermissionPolicy` at `Everybody` on shared puzzle/door parts, allowing any player across the map or wrong team to drag them.
- Granting rewards before marking a chest/door as used, letting rapid double-triggers duplicate rewards if the handler yields.
- Parenting prompts/detectors to unanchored client-owned parts — an exploiter can pull the part close to bypass distance checks (keep interaction anchors anchored or server-owned).

Background, code example and sources: [references/background.md](references/background.md).
