---
name: control-roblox-network-ownership-of-physics
description: "use this when managing Roblox physics network ownership with SetNetworkOwner, SetNetworkOwnershipAuto, CanSetNetworkOwnership, and GetNetworkOwner — preventing passenger vehicle hijack, locking gameplay-critical unanchored parts to the server, understanding anchored-part rules, and avoiding jittery physics (Netzwerkeigentum, SetNetworkOwner, Fahrzeug, Physik, Anti-Cheat, Roblox). Not for full Server Authority rollback setup or client-only anchored visuals."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: physics/network-ownership (default server ownership, capacity and proximity, assembly and anchoring rules, vehicle cargo) and BasePart SetNetworkOwner, SetNetworkOwnershipAuto, CanSetNetworkOwnership in creator-docs commit c8bbcdb."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp; cargo detection is left to the caller"
  resources: "references/background.md"
  tags: "roblox, luau, physics, network-ownership, vehicles, security, server"
  example-task: "Assign a Roblox vehicle's network ownership to the player sitting in the VehicleSeat and revert to automatic ownership when the driver exits."
---
# Control Roblox network ownership of physics

## When to use / not
- Use when assigning or auditing physics simulation authority for unanchored `BasePart` assemblies (vehicles, moving platforms, carried items, projectiles, balls).
- Not for anchored-only scenery (the server always owns anchored `BasePart`s and you cannot override them).
- Not for adopting Roblox's full Server Authority architecture (separate model for authoritative character/physics prediction).
- Never trust physics state of client-owned unanchored parts for critical scoring, teleport checks, or rewards without server-side verification.

## Steps
1. **Understand automatic ownership:** by default the server keeps ownership of every `BasePart`. The engine then hands unanchored parts to clients based on the client's hardware capacity and the character's proximity, so nearby parts are more likely, but not guaranteed, to be owned by that player.
2. **Assign driver ownership explicitly for vehicles:** if a passenger enters a `Seat` before a driver enters the `VehicleSeat`, default rules can hand ownership of the whole mechanism to the passenger. Listen to `vehicleSeat:GetPropertyChangedSignal("Occupant")` on the server, find the driver via `Players:GetPlayerFromCharacter(humanoid.Parent)`, and call `vehicleSeat:SetNetworkOwner(player)` (revert with `SetNetworkOwnershipAuto()` when vacated).
3. **Use `SetNetworkOwner(nil)` conservatively for critical parts:** passing `nil` locks simulation to the server so clients cannot manipulate physics directly — useful for gameplay-critical hazards or projectiles, but overusing it can make interactions feel jittery for players.
4. **Guard with `CanSetNetworkOwnership()`:** check `local ok, reason = part:CanSetNetworkOwnership()` before calling `SetNetworkOwner` so anchored parts or invalid states do not raise runtime errors.
5. **Account for assembly & anchoring rules:** if a mechanism has no anchored parts, setting ownership on one of its assemblies sets ownership for every assembly in it. Anchoring an assembly moves it to the server; after unanchoring, the previous manual state is lost, so reapply the owner you want whenever `Anchored` turns false.
6. **Keep loose cargo synchronized:** assign loose unanchored `BasePart`s on top of a vehicle to the driver for smooth physics, but track only parts still being carried. When a part is unloaded, return it to automatic ownership immediately and stop tracking it.

## Pitfalls
- Calling `SetNetworkOwner` on an anchored `BasePart` — throws an error because the server always owns anchored parts.
- Letting clients own high-value moving goals, orbs, or knockback hazards — exploiters can move or freeze parts they own arbitrarily.
- Setting `SetNetworkOwner(nil)` on every prop near players — causes unnecessary server load and visible client jitter.

Background, code example and sources: [references/background.md](references/background.md).
