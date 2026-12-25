---
name: build-roblox-shooter-games
description: "Build Roblox shooters and ranged weapons: raycast or projectile, instant response on the client, hit checks on the server, spread, recoil, reload, damage falloff, aim help for touch and gamepad, spawns and time to kill. Use for guns, bows, lasers and FPS or third-person shooters."
metadata:
  version: "1.0.0"
  tags: "roblox-shooter, roblox, guns, weapons, raycast, projectiles, hit-detection, fps"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox shooter with rifles, recoil, headshots and hit detection that cheaters cannot abuse."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox shooter games

Shooting has to answer in the same frame, and the server has to decide about damage. Both together work only with prediction: **the client shows, the server checks.**

## The way of a shot

1. **Client:** button pressed, weapon ready? Play sound, muzzle flash and recoil at once, calculate the ray, draw the trail.
2. **Client to server:** weapon, origin, directions, hit player if any, time of the shot. No damage values.
3. **Server:** checks (see below), calculates damage from its own table, reduces health and ammunition.
4. **Server to others:** "player X fired from A to B". They draw it themselves. Send a hit marker to the shooter only after confirmation.

## What the server checks

- Shape of the message: types, no NaN, number of rays as the weapon allows. NaN slips through every `>` comparison, so test `v ~= v`.
- Player alive, weapon owned and equipped, ammunition available, not reloading, round running.
- Rate of fire by server time, with 10 % tolerance.
- Origin near the character's head, for example within 10 studs. Moving players on slow connections need a reserve.
- Target alive, an enemy, within range and close to where the hit was reported.
- **Line of sight:** a ray from the server's view may not pass through a wall. Exclude shooter, target and glass.

```lua
local function isFinite(v: Vector3): boolean
	return v == v and math.abs(v.X) < 1e5 and math.abs(v.Y) < 1e5 and math.abs(v.Z) < 1e5
end

local function hasLineOfSight(origin: Vector3, target: Model, ignore: { Instance }): boolean
	local root = target:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	local result = workspace:Raycast(origin, root.Position - origin, params)
	return result == nil or result.Instance:IsDescendantOf(target)
end
```

If a target may stand half behind cover, check head and torso too and accept one of them.

**Delay:** the target has moved on the server since the client saw it. Either allow a few studs of tolerance or store the positions of the last half second and check against the time of the shot. Limit how far back you go: one finished game
used 0.2 seconds plus 1.5 times the ping, at most 0.45 seconds. Targets that clients draw smoothed appear even later. For
competitive games look at Roblox's server authority, which includes prediction in the engine.

## Ray or projectile

- **Ray:** rifles, lasers, everything fast. Simple and cheap.
- **Projectile:** arrows, rockets, grenades. Calculate the path with a formula, step by step with short rays (or `Spherecast` for thick ones), and only draw the model. Physical parts with `Touched` miss at high speed.

## Feel and balance

- **Time to kill** first: 0.3 to 0.6 seconds feels tactical, 0.8 to 1.5 is friendlier for a young mixed audience. Then `damage = health / (time × shots per second)`.
- Recoil is a pattern that can be learnt plus a little chance. Spread grows with running, jumping and continuous fire, and is shown by the crosshair.
- Each weapon wins at its own distance. Falloff over distance with a curve, not a step.
- Headshots ×1.5 to ×2 at most, or phones have no chance.
- **Input:** touch and gamepad need aim help: slow down near targets, a somewhat wider ray, automatic fire as an option. Give help to the input device, not to the player's rank.

## Spawning

Choose the place with the greatest distance to enemies and without a line of sight, plus one to three seconds of protection that ends with the first shot. Three walkable ways per area and no place that sees everything.

## Test

Two clients, 150 ms delay, some packet loss: shoot at runners, corners, while jumping, at the last bullet, at the moment of death. Send forged messages with a wrong weapon, NaN, target behind the wall and a hundred shots a second.

## Sources

- Roblox Creator Docs: [Implement blasters](https://create.roblox.com/docs/tutorials/curriculums/gameplay-scripting/implement-blasters),
  [Detect hits](https://create.roblox.com/docs/tutorials/curriculums/gameplay-scripting/detect-hits),
  [Raycasting](https://create.roblox.com/docs/workspace/raycasting),
  [Server authority](https://create.roblox.com/docs/projects/server-authority)
- Check of aim points against NaN: [SurvivorCore](https://github.com/TemujinCalidius/SurvivorCore) (MIT)
