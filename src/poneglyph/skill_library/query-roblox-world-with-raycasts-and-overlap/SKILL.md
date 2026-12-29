---
name: query-roblox-world-with-raycasts-and-overlap
description: "use this when a Roblox script must detect what is in front of, under or around something — casting rays with Workspace:Raycast and RaycastParams, reading RaycastResult (Instance, Position, Distance, Material, Normal), sweeping a shape with Spherecast, Blockcast or Shapecast, finding nearby parts with GetPartBoundsInBox, GetPartBoundsInRadius or GetPartsInPart, filtering with ExcludeInstances/IncludeInstances, and replacing deprecated FindPartOnRay (Raycast, Strahl, Treffer erkennen, Sichtlinie, Überlappung, Shapecast, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): workspace/raycasting (direction length, 15,000 stud maximum, filter options, RaycastResult properties, streaming warning, CanQuery), reference/engine/classes/WorldRoot (Raycast, Spherecast, Blockcast, Shapecast signatures and limits, initial-intersection note, GetPartBoundsInBox/GetPartBoundsInRadius bounding boxes, GetPartsInPart exact volume, deprecated FindPartOnRay), reference/engine/datatypes/RaycastParams (ExcludeInstances/IncludeInstances supersede FilterDescendantsInstances/FilterType, CollisionGroup, RespectCanCollide, BruteForceAllSlow, Margin), reference/engine/datatypes/OverlapParams (MaxParts, Tolerance, superseded filter properties). 2026-12-29: Spherecast limits, CanQuery, RespectCanCollide and Margin (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; query results, streaming behaviour and performance were not measured in Studio"
  resources: "references/background.md"
  tags: "roblox, raycast, raycasting, shapecast, spherecast, spatial-query, overlap, line-of-sight"
  example-task: "Check whether a Roblox NPC has a clear line of sight to a player, find the ground under a spawn point, and list parts inside a damage zone."
---
# Query the Roblox world with raycasts and overlap checks

## When to use / not
- Use when code must find the first surface along a line or swept shape, test line of sight, place objects on the ground, or list parts inside a volume.
- Use when old code uses `FindPartOnRay`, `FindPartOnRayWithIgnoreList` or `FindPartsInRegion3`.
- Not for server-side validation of ranged hit reports (see `validate-roblox-combat-hit-reports-for-ranged-weapons`).
- Not for melee hitboxes that the server must validate (see `build-server-checked-melee-hit-detection-in-roblox`).
- Never trust a hit position or target sent by a client; repeat gameplay-relevant queries on the server.

## Steps
1. **Cast a ray:** `workspace:Raycast(origin, direction, params?)` returns a `RaycastResult` or `nil`. The direction vector's magnitude is the ray length; the maximum length is 15,000 studs. Between two points, use `destination - origin` as the direction. Before casting, confirm that positions are finite, inside your world and within the allowed range; treat an invalid segment as no confirmation.
2. **Read the result:** `Instance` (hit `BasePart` or `Terrain` cell), `Position`, `Distance`, `Material`, `Normal`.
3. **Filter:** create `RaycastParams.new()` and set `ExcludeInstances` or `IncludeInstances` (arrays of instances whose descendants are filtered). They can be combined; exclusions win. `IncludeInstances = nil` includes everything, `{}` includes nothing. `FilterDescendantsInstances`, `FilterType` and `AddToFilter` are superseded by these two. `IgnoreWater` skips Terrain water. `CollisionGroup` ignores parts in groups that do not collide with that group. `BasePart.CanQuery = false` excludes a part, but only takes effect when `CanCollide` is also off. Set `RespectCanCollide = true` to decide by `CanCollide` alone, for example so that non-solid parts never block. `BruteForceAllSlow` ignores collision properties and hurts performance; do not use it in live experiences.
4. **Sweep a shape:** `workspace:Spherecast(position, radius, direction, params?)` (maximum radius 256 studs), `workspace:Blockcast(cframe, size, direction, params?)` (maximum size 512 studs) and `workspace:Shapecast(part, direction, params?, cframeOverride?, sizeOverride?)` (actual part geometry). Shape casts travel at most 1024 studs and do not detect parts that initially intersect the shape. `RaycastParams.Margin` expands the cast shape; on `Raycast` a non-zero margin behaves like a sphere cast. The expanded shape is what counts against the size limit.
5. **Find parts in a volume:** `workspace:GetPartBoundsInBox(cframe, size, overlapParams?)` and `workspace:GetPartBoundsInRadius(position, radius, overlapParams?)` test bounding boxes, which is fast but loose for spheres, cylinders, unions and meshes. `workspace:GetPartsInPart(part, overlapParams?)` checks the exact occupied volume and is generally a better choice than `BasePart:GetTouchingParts()`.
6. **Configure overlap:** `OverlapParams.new()` supports `ExcludeInstances`, `IncludeInstances`, `MaxParts` (0 means no limit), `CollisionGroup`, `Tolerance` (clamped 0 to 0.05 studs) and `RespectCanCollide`.
7. **Mind streaming:** with instance streaming, a client may not have distant parts streamed in, so a client raycast may miss. Run authoritative queries on the server.
8. **Reuse params:** members of `RaycastParams` and `OverlapParams` can be changed without creating a new object, so reuse one object in loops.

## Pitfalls
- Passing a unit direction without multiplying by the wanted length, so the ray is only 1 stud long.
- Expecting shape casts to report parts they already overlap at the start.
- Treating bounding-box overlap results as exact contact for non-block shapes.
- Using deprecated `FindPartOnRay` or region methods in new code.
- Relying on client raycasts for hits or rewards while streaming is enabled.

```luau
--!strict
-- ModuleScript on the server: line of sight between two characters.
local MAX_SIGHT = 300 -- studs, example game limit (engine limit 15000)
local WORLD_LIMIT = 20000 -- studs, example
local function hasLineOfSight(from: Model, to: Model): boolean
	local a = from:FindFirstChild("Head")
	local b = to:FindFirstChild("Head")
	if not (a and a:IsA("BasePart") and b and b:IsA("BasePart")) then
		return false
	end
	local p, q = a.Position, b.Position
	-- negated comparisons also reject NaN and infinity
	if not (p.Magnitude <= WORLD_LIMIT and q.Magnitude <= WORLD_LIMIT) then
		return false
	end
	local segment = q - p
	if not (segment.Magnitude > 0 and segment.Magnitude <= MAX_SIGHT) then
		return false
	end
	local params = RaycastParams.new()
	params.ExcludeInstances = { from, to }
	local result = workspace:Raycast(p, segment, params)
	return result == nil
end

return hasLineOfSight
```

Background, more examples and sources: [references/background.md](references/background.md).

