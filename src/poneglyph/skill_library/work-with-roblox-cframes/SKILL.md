---
name: work-with-roblox-cframes
description: "use this when positioning, rotating or moving parts and models in Roblox with CFrames — creating CFrame.new, rotating with CFrame.Angles or fromEulerAnglesXYZ (radians), facing a target with CFrame.lookAt, offsetting in world space versus local space with ToWorldSpace and ToObjectSpace, combining CFrames with multiplication, interpolating with Lerp, moving whole models with PivotTo/GetPivot, handling lowercase aliases such as CFrame.p, and avoiding Model:MoveTo surprises (CFrame, Koordinatensystem, drehen, ausrichten, Modell verschieben, Pivot, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): workspace/cframes (constructors, radians, lookAt, Vector3 offsets, ToWorldSpace relative position and rotation, Lerp), reference/engine/datatypes/CFrame (constructors, LookVector, Inverse, ToWorldSpace, ToObjectSpace equivalent to Inverse() * cf, Lerp, lowercase aliases), reference/engine/classes/PVInstance (PivotTo is the primary way to move models, Changed not fired for Position/Orientation), reference/engine/classes/Model (MoveTo uses PrimaryPart or a non-deterministic root part, avoids obstructions). 2026-12-29: CFrame reference checked. World offset now starts from part.CFrame so rotation is kept. Lowercase CFrame members are documented as functionally equivalent, not deprecated."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; placement, rotation order and PivotTo results were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, cframe, positioning, rotation, pivotto, model, lerp, coordinates"
  example-task: "Place a reward two studs in front of a player regardless of where the player faces, turn a turret toward a target, and move a whole model to a new spot."
---
# Work with Roblox CFrames

## When to use / not
- Use when a part or model must be placed, rotated, aimed at a point, offset relative to another object, or moved as a whole.
- Use when an offset works only while the object faces one direction, or a model moves apart when its parts are set individually.
- Not for physically simulated movement such as elevators, vehicles or launched parts (constraints, forces, network ownership).
- Not for camera scripting (camera views, cutscenes).
- Never move a player's character on the client based on client input alone when the result matters for gameplay; the server decides positions that affect rewards or hits.

## Steps
1. **Position:** `CFrame.new(x, y, z)` or `CFrame.new(vector3)` creates a CFrame at that position. Assign it to `part.CFrame`.
2. **Rotate:** `CFrame.fromEulerAnglesXYZ(rx, ry, rz)` and `CFrame.Angles` take radians, not degrees; convert with `math.rad()`. `fromEulerAnglesYXZ`, `fromOrientation` and `fromAxisAngle` are other constructors.
3. **Face a point:** `CFrame.lookAt(position, target)` points the front surface at the target. To point another face, apply a relative rotation afterwards with `ToWorldSpace`.
4. **World offset:** `part.CFrame + Vector3.new(0, 1.25, 0)` moves along world axes and keeps the rotation. `CFrame.new(part.Position)` starts from the identity rotation, so it would drop the part's rotation.
5. **Local offset:** `other.CFrame:ToWorldSpace(CFrame.new(0, 2, 0))` offsets along the other object's own axes, whatever its rotation. `cf:ToWorldSpace(rotation)` also rotates an object relative to itself. `ToObjectSpace` converts the other way and is equivalent to `cf:Inverse() * other`.
6. **Combine:** multiplying CFrames applies the right-hand transform in the left-hand one's local space; order matters.
7. **Interpolate:** `a:Lerp(b, alpha)` gives a CFrame between two CFrames; `0.7` is 70% of the way from `a` to `b`.
8. **Move models:** `model:PivotTo(targetCFrame)` moves a model and all descendant parts and models so its pivot is at the target; it is the primary function for moving models by script. `GetPivot()` reads the pivot. `PivotTo` does not fire `Changed` for `Position` or `Orientation`, only for `CFrame`.
9. **Know `Model:MoveTo`:** it moves the `PrimaryPart`, or a root part that is not deterministic if none is set, and moves the model up if the target is obstructed. Prefer `PivotTo` for exact placement.
10. **Prefer capitalized members:** lowercase aliases such as `CFrame.p`, `CFrame.lookVector` and `cf:toWorldSpace()` are documented as functionally equivalent to the capitalized members; prefer the capitalized names consistently.

## Pitfalls
- Passing degrees to rotation constructors.
- Adding a `Vector3` when the offset should follow the object's rotation.
- Multiplying CFrames in the wrong order.
- Moving a model by setting each part's `CFrame` instead of `PivotTo`.
- Listening for `Position` changes after `PivotTo`.

```luau
--!strict
-- Server: place a part two studs in front of a character and face the character.
local function placeInFront(character: Model, item: BasePart, distance: number)
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local spot = root.CFrame:ToWorldSpace(CFrame.new(0, 0, -distance))
	item.CFrame = CFrame.lookAt(spot.Position, root.Position)
end
```

Background, more examples and sources: [references/background.md](references/background.md).
