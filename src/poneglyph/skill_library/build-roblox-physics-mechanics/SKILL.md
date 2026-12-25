---
name: build-roblox-physics-mechanics
description: "Build moving and physical mechanics in Roblox: choose between tween, constraint and force, welds and assemblies, doors, elevators, launch pads, ropes, ragdolls, mass and network ownership, and fix jitter, flying parts and pushing exploits. Use for physics objects and contraptions. Not for racing cars."
metadata:
  version: "1.0.0"
  tags: "roblox-physics, roblox, constraints, doors, elevators, ragdoll, network-ownership"
  requires: "code-reading, code-editing"
  example-task: "Build a working elevator, a swinging bridge and a ragdoll in Roblox without jitter."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox physics mechanics

## Choose the method

| Task | Method |
| --- | --- |
| Decoration that moves, nobody stands on it | `TweenService` on the client, anchored |
| Door, drawer, simple gate | tween on the client for the picture, server switches state and collision |
| Platform or elevator with players on it | unanchored, `PrismaticConstraint` or `AlignPosition` and `AlignOrientation` |
| Swing, bridge, wheel, crane | `HingeConstraint`, `RopeConstraint`, `SpringConstraint` |
| Constant movement | `LinearVelocity`, `AngularVelocity` |
| Single push: launch pad, explosion | `ApplyImpulse` |
| Gravity zone, wind | `VectorForce` |

An anchored part that a script moves does not carry characters along. That is the most common reason for elevators through which players fall or from which they slide.

`BodyVelocity`, `BodyPosition`, `BodyGyro` and similar are old. Replace them with the constraints above.

## Basics that prevent errors

- **Assembly:** parts connected rigidly behave as one body. Moving one moves all. One anchored part holds the whole assembly.
- **Weld** with `WeldConstraint`. Set decoration to `Massless` and turn off its collision, or it changes balance.
- **Mass counts:** a force that moves a small crate does nothing to a truck. Calculate with it: `impulse = AssemblyMass × desired speed`.
- **Attachments give direction.** If something turns the wrong way, look at the axes of the attachments, not at the code. Studio can show constraints and forces.
- Give motors limited force. Unlimited force crushes characters and throws parts away.

```lua
-- Server Script: launch pad
local Players = game:GetService("Players")

local pad: BasePart = script.Parent
local UP_SPEED = 90
local lastUse: { [Player]: number } = {}

pad.Touched:Connect(function(hit)
	local player = Players:GetPlayerFromCharacter(hit.Parent)
	if not player or os.clock() - (lastUse[player] or 0) < 0.5 then
		return
	end
	lastUse[player] = os.clock()
	launchRemote:FireClient(player, UP_SPEED) -- the player's client owns the character's physics
end)

Players.PlayerRemoving:Connect(function(player)
	lastUse[player] = nil
end)
```

The client sets it: `root.AssemblyLinearVelocity = Vector3.new(v.X, speed, v.Z)` with its present speed `v`.

## Who calculates?

Unanchored parts are given to nearby players automatically. That feels direct, but jumps on change and can be abused.

- Important objects (ball, payload, elevator): `part:SetNetworkOwner(nil)`, the server calculates.
- What one player controls (vehicle, carried crate): give it to that player and check speed and position on the server.
- `SetNetworkOwner` fails for anchored parts and must be called on the server.
- If all players see everything slightly late, let clients draw a smoothed copy.

## Doors and elevators

- **Door:** the server stores `Open` as an attribute, checks distance and right, and switches `CanCollide`. The client moves the picture. It opens away from the player and does not close while somebody stands in it.
- **Elevator:** `PrismaticConstraint` as `Servo` with a target position, limited speed and force. Cabin with rails, doors only at a standstill, call buttons put floors into a list.

## Ragdoll

Per joint: switch off `Motor6D`, activate a `BallSocketConstraint` with limits, put the humanoid into the `Physics` state, collision for the limbs. Create the constraints in advance and only switch them. For players the change must take place on their client, for NPCs
on the server. End: reverse everything, then `GettingUp`. New avatars with `AnimationConstraint` joints need another way, so look which joints exist.

## Repairs

- **Jitter:** two forces work against each other, ownership changes, or a script sets `CFrame` on an unanchored part.
- **Explodes at the start:** parts overlap. Switch off collision between connected parts (`NoCollisionConstraint`).
- **Falls through:** too fast or too thin. Thicker floor, limit speed, or test the way with a cast.
- **Sleeps:** resting parts wake up only when touched; give a small impulse.
- **Slow:** too many unanchored parts. Anchor what does not move, simplify collision to `Box` or `Hull`.
- **Players fling others:** put characters into a group without collision between them and limit the speed of loose parts.

## Sources

- Roblox Creator Docs: [Assemblies](https://create.roblox.com/docs/physics/assemblies),
  [Mover constraints](https://create.roblox.com/docs/physics/mover-constraints), [Mechanical constraints](https://create.roblox.com/docs/physics/mechanical-constraints),
  [Network ownership](https://create.roblox.com/docs/physics/network-ownership), [Create elevators](https://create.roblox.com/docs/tutorials/use-case-tutorials/physics/create-elevators)
