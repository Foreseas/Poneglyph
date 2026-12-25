---
name: generate-roblox-maps-procedurally
description: "Generate Roblox maps, mazes, dungeons, terrain and endless worlds from a seed: data before parts, room kits with connectors, guaranteed paths, noise terrain, chunks, loading over several frames, cleanup and fairness. Use for random levels, roguelikes, runners and infinite worlds."
metadata:
  version: "1.0.0"
  tags: "roblox-procedural-generation, roblox, terrain-generation, random-maps, maze, dungeon, seed, noise"
  requires: "code-reading, code-editing"
  example-task: "Generate random dungeon floors and an endless terrain for my Roblox game."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Generate Roblox maps procedurally

Random maps alone are not interesting, they are merely different. Decide first what should vary (route, danger, reward) and what must always be there (start, goal, rest, one surprise).

## Data first, parts second

1. `generate(seed) → plan`: a pure function that returns a grid, a list of rooms or heights. No instances.
2. `validate(plan)`: is it solvable, long enough, are the necessary rooms there? If not, the next seed.
3. `build(plan)`: creates parts, spread over several frames.

A pure function can be tested a thousand times in a second, and the same seed gives the same map again. Use `Random.new(seed)` and pass it on; `math.random` is shared by everything. Save the seed with errors and records, and one version number, since any change to the algorithm changes all maps.

```lua
-- Maze as a spanning tree: every cell can be reached
local DIRECTIONS = { Vector2.new(1, 0), Vector2.new(-1, 0), Vector2.new(0, 1), Vector2.new(0, -1) }

local function key(cell: Vector2): string
	return `{cell.X},{cell.Y}`
end

local function carve(cols: number, rows: number, seed: number): { [string]: { [string]: boolean } }
	local rng = Random.new(seed)
	local start = Vector2.new(1, 1)
	local open = { [key(start)] = {} } -- cell -> set of connected neighbours
	local stack = { start }
	while #stack > 0 do
		local cell = stack[#stack]
		local free = {}
		for _, direction in DIRECTIONS do
			local nextCell = cell + direction
			local inside = nextCell.X >= 1 and nextCell.X <= cols and nextCell.Y >= 1 and nextCell.Y <= rows
			if inside and not open[key(nextCell)] then
				table.insert(free, nextCell)
			end
		end
		if #free == 0 then
			table.remove(stack)
		else
			local chosen = free[rng:NextInteger(1, #free)]
			open[key(chosen)] = { [key(cell)] = true }
			open[key(cell)][key(chosen)] = true
			table.insert(stack, chosen)
		end
	end
	return open
end
```

Afterwards open about 10 to 15 % of the dead ends, so that there are circular routes. In a pure maze a pursued player has no chance.

## Methods

| Method | For |
| --- | --- |
| **Room kit:** built rooms with connector attachments | dungeons, horror, backrooms; looks best |
| **Fixed row with random pieces** | obby tower, runner, bus route |
| **Maze** as above | labyrinths |
| **Noise** (`math.noise`) | terrain, islands, forests, ore |
| **Scattering** with a minimum distance | trees, chests, enemies |

**Room kit:** the main route first (start, some rooms, boss, exit), then side branches with rewards. Place a room by setting its entrance connector to the open exit, then check overlap with stored boxes instead of physics. If nothing fits, go back a step; after some attempts choose a new seed.
Close open exits with a wall.

**Terrain:** several layers of noise with decreasing strength. `math.noise` returns 0 at whole numbers, so scale the coordinates (`x / 80`) and add an offset from the seed. Write with `Terrain:WriteVoxels` in areas of about 32 × 32 × 32 cells, resolution 4. Flatten the surroundings of start and buildings.

## Building without a standstill

- Work until about 4 ms are used, then `task.wait()`. A loading screen shows real progress.
- Finish models first, set `Parent` last. Clone prepared templates.
- Build shared walls only once. Combine straight wall pieces into long parts.
- Anchor everything. Walls need `CanCollide`, or NPC paths go through them.
- Let the server build what counts for collision and fairness. Pure decoration can be created by each client from the same seed, which saves traffic.
- On clearing: one folder per map, `Destroy()` once, clear terrain areas, end connections.

## Endless worlds

Divide into chunks. Build those near players, remove those far from **all** players, and keep changes by players separately as a list per chunk. Do not go farther than some ten thousand studs from the centre, because positions become inaccurate; shift the world back or let players wrap around.

## Fair and good

- Difficulty comes from the plan: danger points per room, rising with distance, a quiet room after a hard one.
- Rewards never behind something impossible. Check that keys lie before their doors.
- Weights against repetition: a room chosen recently becomes less likely.
- Landmarks and colours per section, or everything looks the same.
- Show 20 maps as pictures side by side. If you cannot tell them apart, you need better parts, not more chance.

## Test

A thousand seeds through `validate`, the longest and the shortest map by hand, building time on a weak server, ten maps in a row while watching memory, joining during construction.

## Sources

- Maze as data, braided dead ends, building separately: [sounder](https://github.com/MaxQiisagayassrigger/sounder) (MIT). Route from a seed:
  [last-bus-home](https://github.com/MaxQiisagayassrigger/last-bus-home) (MIT)
- Roblox Creator Docs: [Terrain](https://create.roblox.com/docs/parts/terrain), [Random](https://create.roblox.com/docs/reference/engine/datatypes/Random)
