---
name: build-roblox-obby-games
description: "Build a Roblox obby or tower: jump distances that work, fair difficulty, checkpoints, kill bricks, moving and vanishing platforms, stage skips, timers and leaderboards protected against teleport cheats. Use for obstacle courses, parkour, difficulty charts and towers."
metadata:
  version: "1.0.0"
  tags: "roblox-obby, roblox, parkour, platformer, checkpoints, stages, tower"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox obby with 50 stages, checkpoints, moving platforms and a leaderboard for the fastest time."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox obby games

Good obbies are fair: whoever falls knows why and is back within two seconds. Everything else is decoration.

## Know what a character can do

The default character walks 16 studs per second and jumps about 7 studs high. Measure the farthest jump with your own settings, because gravity, speed and jump height change it, and set the project values
in `StarterPlayer` before building.

| Gap (share of the farthest jump) | Feeling |
| --- | --- |
| up to 50 % | beginner, for the first stages |
| 50 to 70 % | normal |
| 70 to 85 % | hard, on phones too |
| over 85 % | only for expert stages |

Platforms under 3 studs are very hard on phones. Test each stage with touch controls.

## Difficulty curve

1. **Teach:** a new element first appears without danger.
2. **Use:** the same with a fall.
3. **Combine:** with something known.
4. **Break:** an easy stage with a view, a joke, a reward.

One new idea about every five stages. If over a third of players stop at one stage, it is too hard or unclear; make it easier or move it back. Do not use invisible traps and leaps of faith; they are only funny once.

## Checkpoints

One table with the order, one attribute per checkpoint. The server saves the highest stage and accepts only the next one:

```lua
local Players = game:GetService("Players")

local function onCheckpointTouched(checkpoint: SpawnLocation, hit: BasePart)
	local player = Players:GetPlayerFromCharacter(hit.Parent)
	if not player then
		return
	end
	local stage = checkpoint:GetAttribute("Stage")
	local current = player:GetAttribute("Stage") or 0
	if stage ~= current + 1 then
		return -- already reached, or stages were skipped
	end
	player:SetAttribute("Stage", stage) -- save it in the profile as well
	player.RespawnLocation = checkpoint
end
```

- Always set `RespawnLocation`, also when the profile has loaded. Otherwise the player may appear at any neutral spawn.
- Set `Players.RespawnTime` to about 1 second. Long waiting after a fall is the main reason for leaving.
- A stage skip for Robux or a video must not be the answer to a bad stage. Offer it only after several falls.

## Obstacles

- **Kill parts:** use tags with `CollectionService` and one script, not a script in every part. Because the client controls its character, cheaters can suppress `Touched`; that matters only for rankings.
- **Moving platforms:** a part moved by `CFrame` does not carry the player along. Use physics, for example `AlignPosition` or `PrismaticConstraint` with an unanchored platform owned by the server.
- **Vanishing platforms:** show it clearly (colour, shaking) at least half a second earlier. Run the rhythm on the client from `workspace:GetServerTimeNow()`, then it is the same for everybody and smooth.
- **Rotating bars:** constant speed, contrast colour, always a safe place in between.

Players should not block each other: put characters in a collision group that does not collide with itself.

## Times and rankings

The server starts the clock when the character leaves the start and stops it at the finish. It never accepts a time from the client. A run counts only if all checkpoints came in order and no section was faster than physically possible
(distance divided by top speed, with some tolerance). Save best times as whole milliseconds.

## Reasons to come back

Daily or weekly random tower from finished sections with the same seed for everybody, medals for times, ghosts of the best run, a race with friends, trails and titles for difficult stages.

## Sources

- Roblox Creator Docs: [Mover constraints](https://create.roblox.com/docs/physics/mover-constraints),
  [Server-side detection](https://create.roblox.com/docs/scripting/security/server-side-detection) (fastest possible time),
  [Rewarded video for obbies](https://create.roblox.com/docs/production/promotion/rewarded-video-playbooks/obby)
