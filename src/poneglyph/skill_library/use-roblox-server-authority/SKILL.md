---
name: use-roblox-server-authority
description: "Decide on and use Roblox's server authority mode: client prediction, rollback and resimulation, BindToSimulation, input actions, synchronized attributes, conversion steps, smoothing and what is not supported yet. Use for competitive games, movement cheats and prediction problems."
metadata:
  version: "1.0.0"
  tags: "roblox-server-authority, roblox, prediction, rollback, netcode, anti-cheat, bindtosimulation"
  requires: "code-reading, code-editing"
  example-task: "Should my competitive Roblox game use server authority, and how do I convert it?"
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Use Roblox server authority

In the normal model each client controls its own character, so speed and flying cheats have to be found afterwards. With **server authority** the server calculates everything; clients send only inputs and predict the result. If they were wrong, they
go back and calculate again (rollback).

## Should you?

| For it | Against it |
| --- | --- |
| Competition, ranking, shooter, ball games | Tycoon, simulator, roleplay: remote checks are enough |
| Movement cheats destroy the game | Much code that moves characters or vehicles on the client |
| New project | Large old project with many `Tool` objects |

The function was still labelled beta in parts of the docs in December 2026. Read the current state and limits first, and try it in a copy.

## Switching on

`Workspace.AuthorityMode = Server` in Studio. This also sets: `NextGenerationReplication`, `PlayerScriptsUseInputActionSystem`, `SignalBehavior = Deferred`, `UseFixedSimulation` and `StreamingEnabled`. Deferred signals and streaming alone can break old scripts, so switch these on one at a time and test before you
change the mode.

## The core: one simulation, on both sides

Rules that affect the game run in a ModuleScript which client **and** server load, inside `RunService:BindToSimulation()`:

```lua
-- ReplicatedStorage.Simulation (ModuleScript), required by a server Script and a LocalScript
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Simulation = {}

function Simulation.start()
	RunService:BindToSimulation(function(dt: number)
		for _, player in Players:GetPlayers() do
			local character = player.Character
			local humanoid = character and character:FindFirstChild("Humanoid")
			local inputs = player:FindFirstChild("Inputs")
			local sprint = inputs and inputs:FindFirstChild("Sprint", true)
			if humanoid and sprint then
				local stamina = character:GetAttribute("Stamina") or 100
				local sprinting = sprint:GetState() and stamina > 0
				humanoid.WalkSpeed = if sprinting then 24 else 16
				character:SetAttribute("Stamina", math.clamp(stamina + (if sprinting then -20 else 10) * dt, 0, 100))
			end
		end
	end)
end

return Simulation
```

Rules for this function:

- **Same input, same result.** No `os.clock()`, no unseeded random numbers, no waiting, no requests. It can run several times for the same moment.
- **State in attributes** of predicted instances, not in local variables, since variables are not rolled back. Only the first 64 attributes per instance count, and texts up to 50 characters.
- **Inputs from the Input Action System.** The `InputContext` instances must be below the `Player`, so the server copies them there on joining. Do not use `UserInputService` in the simulation.
- **Only properties and methods marked with "Simulation Access"** in the API reference.
- **Creating** (`Instance.new`, `Clone`) is allowed and is merged with the server's copy. **Destroying is not**: mark by attribute and remove it outside, for example in `RunService.PostSimulation`.
- Sound, particles and interface do not belong in it, because they would start several times. Let them react to changes of state.

## Limits to plan for

`Tool` objects were not fully supported at the time of writing: equip by cloning and welding. Remote events do not arrive in a fixed order with attribute changes, so do not mix both for one action. What remains server matter: money, items, damage from tables, purchases.

## Smoothing

Other players' actions cannot be predicted, so small corrections are normal. If they are visible: make the simulated object invisible and let a visual copy follow it with `TweenService:SmoothDamp` (about 0.07 seconds). Many corrections in quiet scenes are an error: the two sides calculate differently.

## Convert step by step

1. Copy of the game; the new settings one by one.
2. Move input to the Input Action System.
3. Movement into the simulation, then stamina and dash, then weapons.
4. Remove client code that sets `CFrame`, speed or network ownership.
5. Remove old movement checks only when the new way has proved itself.

## Test

Network Simulator with 100 to 200 ms, jitter and 2 % loss: is walking immediate, do hits count, how often does the character jump back? Then with several clients, collisions between players, stun during a dash, and on a weak phone, because resimulating costs computing time.

## Sources

- Roblox Creator Docs: [Server authority](https://create.roblox.com/docs/projects/server-authority),
  [Techniques](https://create.roblox.com/docs/projects/server-authority/techniques),
  [Input Action System](https://create.roblox.com/docs/input/input-action-system), [Network Simulator](https://create.roblox.com/docs/studio/network-simulator)
