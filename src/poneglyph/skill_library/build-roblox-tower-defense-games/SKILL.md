---
name: build-roblox-tower-defense-games
description: "Build a Roblox tower defense game: enemies as light data on a path, client rendering, tower placement checked by the server, targeting, upgrades, wave tables, balance and co-op money. Use for tower defense and similar wave games with hundreds of moving enemies."
metadata:
  version: "1.0.0"
  tags: "roblox-tower-defense, roblox, towers, waves, enemies, placement, strategy"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox tower defense game with placement, upgrades, targeting, waves and co-op."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox tower defense games

The technical question decides early: 300 enemies as humanoid models with physics do not work. Treat enemies as **numbers on a track** and let the clients draw them.

## Enemies are distances

A path is a list of points. An enemy is only `{ id, kind, distance, speed, health }`. The server increases `distance` and calculates the position from it when needed.

```lua
-- points: { Vector3 }, starts[i]: distance from the beginning to points[i]
local function positionAt(points: { Vector3 }, starts: { number }, distance: number): Vector3
	for i = #points - 1, 1, -1 do
		if distance >= starts[i] then
			local length = starts[i + 1] - starts[i]
			local alpha = math.clamp((distance - starts[i]) / length, 0, 1)
			return points[i]:Lerp(points[i + 1], alpha)
		end
	end
	return points[1]
end
```

- One loop on the server moves all enemies, 10 to 20 times per second. No script and no loop per enemy.
- The server sends "enemy 42 of kind 3 appeared at time T", then only changes (slowed, stunned, dead). Clients calculate the way themselves and move models smoothly each frame.
- Move many models with `workspace:BulkMoveTo()`, parts anchored, collision and touch off. Take models from a pool.
- Send speed changes with time and distance, so that clients do not drift away. Correct small differences gently.

## Towers

**Placing:** the client shows a ghost in green or red. The server checks everything again: money, limit, owned tower, position on allowed ground, distance to other towers and to the path. Never accept a price or damage value from the client.

**Targeting:** first, last, strongest, nearest. "First" is simply the greatest `distance`. Compare squared distances, and search only when the tower is ready to fire, not each frame. For many towers sort enemies once per step.

**Damage** takes effect on the server at the time of the shot; the flying projectile is a picture on the client. If the projectile has to be real (slow, dodgeable), store its hit time.

**Upgrades** come from a table per level: price, damage, range, rate, special ability. Selling returns part of the money actually spent, so save this sum with the tower.

## Balance

Begin with one number per wave: **total health** the defence must destroy.

- `damage needed per second = total health / time in range`. Compare it with what a player can afford by then. A simple table shows impossible and boring waves before anybody plays.
- Each tower needs a reason: single target, area, slowing, support, against armour or flying. If one tower is best against everything, the game is over as a strategy game.
- Each enemy asks a question: fast ones, armoured ones, groups, shields, flying ones. Announce new ones before they come.
- Damage per money spent may rise a little with upgrades, so that saving up pays off, but not so much that early towers are useless.

## Waves and pace

Waves are data: `{ time, kind, count, gap }`. Give a bonus for starting early, a speed button and a short break before the boss. A run takes 10 to 20 minutes; give rewards for defeats too, depending on the wave reached.

## Playing together

Scale health with the number of players at the start of the wave, less than linearly. Give each player their own money, make sending money possible, limit towers per player, and hand over or sell towers of players who leave. Decide by vote what concerns all (speed, start).

## Test

500 enemies with 8 players on a weak phone; join in the middle of a wave; two players place on the same spot at the same time; sell during an upgrade; lose and start again three times.

## Sources

- Roblox Creator Docs: [Improve performance](https://create.roblox.com/docs/performance-optimization/improve),
  [BulkMoveTo](https://create.roblox.com/docs/reference/engine/classes/WorldRoot#BulkMoveTo),
  [Remote events](https://create.roblox.com/docs/scripting/events/remote)
- The balance and data design here is general tower defense practice and is not taken from one of the evaluated projects
