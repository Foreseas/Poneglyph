---
name: build-roblox-placement-systems
description: "Build a Roblox placement and building system: ghost preview on the client, grid snapping and rotation, checks for overlap, plot borders and limits, placing and removing on the server, storing positions relative to the plot, compact saving and loading, and controls for mouse, touch and gamepad. Use for furniture, base building, sandbox and farm plots."
metadata:
  version: "1.0.0"
  tags: "roblox-placement, roblox, building-system, grid-snap, furniture, plot, sandbox, base-building"
  requires: "code-reading, code-editing"
  example-task: "Let players place and rotate furniture on a grid inside their plot in Roblox, and save the layout."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game development practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox placement systems

Placement has two halves. The client shows a ghost that follows the pointer and tells the player whether the spot is valid. The server decides again from scratch and builds the real thing.

Grid size, whether there are plots, prices, limits and which items can be placed come from the person's request and the game's existing item data. `Chair` and the numbers below are examples. Build the parts that were asked for: a game without an economy needs no prices, and one shared build area needs no plot ownership.

## Data first

- **Catalogue:** one table per placeable item: model name and footprint in grid cells, plus what the game uses of price, limit per plot and where it may stand (floor, wall, on tables). If the game already has an item table, add these fields there.
- **Placed item:** `{ id = "Chair", x = 3, y = 0, z = -2, rot = 1 }`: grid cell relative to the plot origin and rotation in quarter turns. Never world positions, and never the parts themselves.
- **Plot:** a part or attachment that marks the origin and the size. Everything is computed from `plot.CFrame`, so a plot can sit anywhere and at any angle.

## Snap

```lua
-- Shared module: used by the client for the ghost and by the server for the check
local GRID = 2 -- studs per cell; an example value, fit it to the size of the game's models

local Placement = {}

function Placement.toCell(plotCFrame: CFrame, worldPosition: Vector3): Vector3
	local localPosition = plotCFrame:PointToObjectSpace(worldPosition)
	return Vector3.new(math.round(localPosition.X / GRID), 0, math.round(localPosition.Z / GRID))
end

function Placement.toCFrame(plotCFrame: CFrame, cell: Vector3, rot: number, height: number): CFrame
	local offset = Vector3.new(cell.X * GRID, height / 2, cell.Z * GRID)
	return plotCFrame * CFrame.new(offset) * CFrame.Angles(0, math.rad(90) * rot, 0)
end

function Placement.footprint(size: Vector3, rot: number): Vector3
	if rot % 2 == 1 then
		return Vector3.new(size.Z, size.Y, size.X)
	end
	return size
end

return Placement
```

Client and server must use the same module. Two copies of the maths drift apart, and then the ghost says yes where the server says no.

## The ghost (client)

1. Clone the model, make it half transparent, turn off `CanCollide`, `CanQuery` and `CanTouch`.
2. Each frame: ray from the pointer (`camera:ViewportPointToRay`) with the ghost and the character excluded, hit position to cell, cell to CFrame, move the ghost with `PivotTo`. A short lerp makes it glide instead of jump.
3. Colour it green or red from the same validity function the server uses.
4. Rotate with R or a button, confirm with click, tap on a "Place" button, or the gamepad trigger. On touch, do not place on the first tap: let the player drag the ghost and confirm.
5. On confirm send only `id`, cell and rotation.

## The check (server)

In this order, and stop at the first failure:

1. The id exists in the catalogue. Cell values are whole numbers in a sane range, rotation is 0 to 3.
2. The player owns the plot, and has the item or the money.
3. The footprint lies inside the plot borders.
4. No overlap: either a table of occupied cells per plot (fast and exact for grid games), or `workspace:GetPartBoundsInBox(cframe, size - Vector3.new(0.1, 0.1, 0.1), params)` against other placed models. The small shrink lets neighbours touch.
5. Limits: items per plot in total and per kind.

Then take the cost, clone the model, `PivotTo`, anchor it, parent it into the plot's folder, mark its cells, and add the entry to the player's data. Removing is the reverse with a refund you choose.

## Save and load

- Save the list of placed items in the player's data. A layout of some hundred items is a few kilobytes; a data store key holds 4 MB.
- For thousands of blocks pack each entry into numbers or a `buffer`, and keep a version number in the save for later changes.
- Loading: build in batches, for example 50 models per frame with `task.wait()` between them, so the server does not stall when a large base appears.
- An item whose id no longer exists in the catalogue must not break loading. Skip it and refund it.

## Good to use

- Show the footprint as a flat outline under the ghost, and the grid lines near it.
- "Move" picks up an existing item into the ghost state; "Remove" needs a confirmation only for expensive things.
- Undo for the last placement saves much frustration.
- Free placement without a grid: keep the raw position relative to the plot rounded to 0.1 studs, and use the overlap query. Stacking on tables needs the ray to accept placed items as ground and a flag in the catalogue.
- Wall items: use the hit normal of the ray to align, and allow only surfaces marked as walls.

## Performance

Placed models are anchored, with `CanTouch = false`. Decoration needs no collision at all. Many unique meshes cost more than many copies of the same one. With streaming on, mark a multi-part item as an atomic model, and keep the plot floor persistent for its owner.

## Sources

- Roblox Creator Docs: [Raycasting](https://create.roblox.com/docs/workspace/raycasting),
  [CFrames](https://create.roblox.com/docs/workspace/cframes),
  [Models](https://create.roblox.com/docs/parts/models),
  [Data stores](https://create.roblox.com/docs/cloud-services/data-stores)
