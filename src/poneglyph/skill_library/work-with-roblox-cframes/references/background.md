# Work with Roblox CFrames — Background

## Basics
A `CFrame` (coordinate frame) holds global X, Y, Z coordinates and rotation data for each axis.

| Constructor | Use |
| --- | --- |
| `CFrame.new()` | Identity at (0, 0, 0). |
| `CFrame.new(x, y, z)`, `CFrame.new(vector3)` | Position. |
| `CFrame.lookAt(at, lookAt, up?)` | Position at `at`, front surface toward `lookAt`. |
| `CFrame.fromEulerAnglesXYZ(rx, ry, rz)` | Rotation in radians. |
| `CFrame.Angles(rx, ry, rz)` | Rotation in radians. |
| `CFrame.fromEulerAnglesYXZ`, `fromOrientation`, `fromAxisAngle` | Other rotation orders and forms. |

Degrees must be converted with `math.rad()`.

## Offsets
- World axes: `part.CFrame + Vector3.new(0, 1.25, 0)` keeps the rotation. `CFrame.new(part.Position)` has the identity rotation.
- Object axes: `blueCube.CFrame:ToWorldSpace(CFrame.new(0, 2, 0))` offsets along the blue cube's own Y axis.
- Relative rotation: `redBlock.CFrame:ToWorldSpace(CFrame.fromEulerAnglesXYZ(0, math.rad(70), math.rad(20)))`.
- `CFrame:ToObjectSpace(...)` transforms world CFrames into object space; equivalent to `CFrame:Inverse() * cf`.
- `PointToWorldSpace`, `PointToObjectSpace`, `VectorToWorldSpace`, `VectorToObjectSpace` transform points and vectors.

The front surface faces along `LookVector`, the negated `ZVector`. So a local offset of `CFrame.new(0, 0, -d)` lies in front of the object.

## Interpolation
`a:Lerp(b, alpha)` interpolates position and rotation between two CFrames.

## Models
- `PVInstance:PivotTo(targetCFrame)` transforms the instance and descendant PVInstances so the pivot is at the target. It is the primary function to move models via scripting. For efficiency, `Changed` is not fired for `Position` and `Orientation` of parts moved this way, only for `CFrame`.
- `PVInstance:GetPivot()` returns the pivot.
- `Model:MoveTo(position)` moves the `PrimaryPart`; without one it uses a root part that is not deterministic, so set a primary part. If the target is obstructed, the model is moved upward until nothing is in the way; use `PivotTo` if that is not wanted. Rotation is not preserved by `MoveTo`.

## Lowercase aliases
`CFrame.p`, `lookVector`, `cf:inverse()`, `cf:lerp()`, `cf:toWorldSpace()` and similar lowercase members are documented as functionally equivalent to the capitalized members; the source entries carry no deprecation message. Prefer the capitalized names for consistency.

## Examples (`--!strict`)
```luau
--!strict
-- Turn a turret's front toward a target, then move a model so its pivot lands on a marker.
local function aimAt(turret: BasePart, target: Vector3)
	turret.CFrame = CFrame.lookAt(turret.Position, target)
end

local function moveModelTo(model: Model, marker: BasePart)
	model:PivotTo(marker.CFrame * CFrame.new(0, 3, 0))
end

local function halfway(a: BasePart, b: BasePart): CFrame
	return a.CFrame:Lerp(b.CFrame, 0.5)
end

return { aimAt = aimAt, moveModelTo = moveModelTo, halfway = halfway }
```

## Sources
- https://create.roblox.com/docs/workspace/cframes
- https://create.roblox.com/docs/reference/engine/datatypes/CFrame
- https://create.roblox.com/docs/reference/engine/classes/PVInstance
- https://create.roblox.com/docs/reference/engine/classes/Model
