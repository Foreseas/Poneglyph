# Query the Roblox world with raycasts and overlap checks — Background

## Raycasts
`WorldRoot:Raycast(origin: Vector3, direction: Vector3, raycastParams?: RaycastParams): RaycastResult?` casts from an origin along a direction. The magnitude of the direction is the ray length; parts farther away are not tested. Maximum length: 15,000 studs. `CFrame.LookVector` multiplied by a length is a convenient direction. Without params, all parts are considered and Terrain water is not ignored.

`RaycastResult`: `Instance`, `Position`, `Distance`, `Material`, `Normal`.

Deprecated: `FindPartOnRay`, `FindPartOnRayWithIgnoreList`, `FindPartOnRayWithWhitelist` — use `Raycast` with `RaycastParams`. Deprecated region queries (`FindPartsInRegion3` and variants, `IsRegion3Empty`) are replaced by the overlap queries below.

## RaycastParams
| Member | Meaning |
| --- | --- |
| `ExcludeInstances` | Instances whose descendants are excluded. |
| `IncludeInstances` | Instances whose descendants are included. `nil` includes everything, `{}` includes nothing. Exclusions win over inclusions. |
| `IgnoreWater` | Ignore Terrain water. |
| `CollisionGroup` | Parts in groups that do not collide with this group are ignored; default group if omitted. |
| `RespectCanCollide` | Use `CanCollide` instead of `CanQuery`. Without it `CanQuery` decides, and `CanQuery = false` is effective only with `CanCollide` disabled. |
| `BruteForceAllSlow` | Ignore collision properties and check every part; negative performance impact, not for live experiences. |
| `Margin` | Expands the cast shape; must be finite and >= 0, default 0. The size limit applies to the expanded shape. Non-zero on `Raycast` behaves as a sphere cast. |
| `SizeGradient` | Scales the cast shape over the cast length; >= -1, default 0. |
| `FilterDescendantsInstances`, `FilterType`, `AddToFilter` | Superseded by `ExcludeInstances`/`IncludeInstances`. |

## Shape casts
| Method | Start | Limits |
| --- | --- | --- |
| `Spherecast(position, radius, direction, params?)` | sphere center | radius max 256 studs, distance max 1024 studs |
| `Blockcast(cframe, size, direction, params?)` | block CFrame | size max 512 studs, distance max 1024 studs |
| `Shapecast(part, direction, params?, cframeOverride?, sizeOverride?)` | part geometry | distance max 1024 studs; cannot use Terrain geometry |

All three return the first collision as `RaycastResult`; `Distance` is how far the shape travelled, `Position` the intersection point. Unlike `GetPartsInPart`, they do not detect parts that initially intersect the shape. Invalid inputs throw.

## Overlap queries
- `GetPartBoundsInBox(cframe, size, overlapParams?)`: parts whose bounding boxes overlap the box.
- `GetPartBoundsInRadius(position, radius, overlapParams?)`: parts whose bounding boxes overlap the sphere.
- `GetPartsInPart(part, overlapParams?)`: parts sharing occupied space with the given part, using a full geometric check; the part must be in the same `WorldRoot`. More accurate, less efficient than the bounding-box queries.

`OverlapParams`: `ExcludeInstances`, `IncludeInstances`, `MaxParts` (0 = no limit), `CollisionGroup`, `Tolerance` (clamped 0–0.05 studs), `RespectCanCollide`, `BruteForceAllSlow`. `FilterDescendantsInstances`, `FilterType` and `AddToFilter` are superseded.

## Streaming
With instance streaming enabled, a client may not have distant parts streamed in, so a client raycast may not detect a hit. Low-detail imposters can also affect client results. Gameplay decisions belong on the server.

## Examples (`--!strict`)
```luau
--!strict
-- Server: find the ground below a point, and list parts whose bounding boxes overlap a sphere.
local function groundBelow(point: Vector3, ignore: { Instance }): RaycastResult?
	local params = RaycastParams.new()
	params.ExcludeInstances = ignore
	params.IgnoreWater = true
	return workspace:Raycast(point, Vector3.new(0, -200, 0), params)
end

-- Returns parts, possibly several per character; map and deduplicate if you need characters.
local function partsNear(center: Vector3, radius: number, only: { Instance }): { BasePart }
	local params = OverlapParams.new()
	params.IncludeInstances = only
	return workspace:GetPartBoundsInRadius(center, radius, params)
end

-- First result is false when the inputs are invalid, so "no hit" stays distinguishable.
local function sweepSphere(from: Vector3, to: Vector3, radius: number): (boolean, RaycastResult?)
	local params = RaycastParams.new()
	local margin = 0 -- keep equal to any Margin you assign to params
	local dir = to - from
	if not (radius > 0 and radius + margin <= 256 and dir.Magnitude > 0 and dir.Magnitude <= 1024) then
		return false, nil
	end
	return true, workspace:Spherecast(from, radius, dir, params)
end

return { groundBelow = groundBelow, partsNear = partsNear, sweepSphere = sweepSphere }
```

## Sources
- https://create.roblox.com/docs/workspace/raycasting
- https://create.roblox.com/docs/reference/engine/classes/WorldRoot
- https://create.roblox.com/docs/reference/engine/datatypes/RaycastParams
- https://create.roblox.com/docs/reference/engine/datatypes/OverlapParams
- https://create.roblox.com/docs/reference/engine/datatypes/RaycastResult
- https://create.roblox.com/docs/reference/engine/classes/BasePart
