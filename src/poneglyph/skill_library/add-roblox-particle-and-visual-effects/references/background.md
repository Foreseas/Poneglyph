# Add Roblox particle and visual effects — Background

## ParticleEmitter
Emits customizable 2D images, useful for fire, smoke and sparks. Parent to an `Attachment` or `BasePart`. On a part, particles spawn randomly within the bounding box or shape; `EmissionDirection` chooses the face. Rotating the parent part changes the emission direction; an attachment can be rotated instead.

| Property | Notes |
| --- | --- |
| `Texture` | Image per particle; PNG with transparent background recommended. |
| `Color` | `ColorSequence`, constant or gradient over lifetime. |
| `Size`, `Transparency`, `Squash` | Appearance over lifetime. |
| `Lifetime` | Seconds, `NumberRange`; capped at 20. |
| `Speed` | `NumberRange`, studs per second, chosen at emission; later changes do not affect active particles. |
| `Rate` | Particles per second; up to 400, 100 on mobile. |
| `Enabled` | False stops new particles; existing ones remain until they expire or `Clear()` is called. When disabled, `Emit()` can emit a one-off burst. |
| `EmissionDirection`, `SpreadAngle`, `Shape`, `Orientation` | Direction and distribution. |

`ParticleEmitter:Emit(particleCount?: int)`: instantly emits the given number; default 16.

Performance: overdraw from overlapping transparent particles is costly on the GPU. For large rain areas, lower emitters, shorten lifetime, reduce rate, or cover a smaller area.

## Beam
Renders a texture between two `Attachment` objects. Create two parts, add an attachment to each, add a `Beam`, assign `Attachment0` and `Attachment1` to different attachments. If either attachment is removed, the beam stops rendering. Customization: texture, constant or gradient color, transparency, width at each attachment, facing camera, curve.

## Trail
Creates a trail between and behind two attachments as they move; useful for sword slashes, projectiles or footprints. Insert two attachments and a trail into the part, assign both attachments, position them for the wanted width (closer attachments make a narrower trail), and move the part. If either attachment is removed, the trail stops rendering. `Lifetime` is the trail duration in seconds; smaller values shorten the trail.

## Beam and trail example (`--!strict`)
```luau
--!strict
-- Create a beam between two parts and a trail on a moving part.
local function addBeam(a: BasePart, b: BasePart, parent: Instance): Beam
	local a0 = Instance.new("Attachment")
	a0.Parent = a
	local a1 = Instance.new("Attachment")
	a1.Parent = b
	local beam = Instance.new("Beam")
	beam.Attachment0 = a0
	beam.Attachment1 = a1
	beam.Width0 = 0.5
	beam.Width1 = 0.5
	beam.Parent = parent
	return beam
end

local function addTrail(part: BasePart, width: number): Trail
	local top = Instance.new("Attachment")
	top.Position = Vector3.new(0, width / 2, 0)
	top.Parent = part
	local bottom = Instance.new("Attachment")
	bottom.Position = Vector3.new(0, -width / 2, 0)
	bottom.Parent = part
	local trail = Instance.new("Trail")
	trail.Attachment0 = top
	trail.Attachment1 = bottom
	trail.Lifetime = 0.3
	trail.Parent = part
	return trail
end

return { addBeam = addBeam, addTrail = addTrail }
```

## Sources
- https://create.roblox.com/docs/effects/particle-emitters
- https://create.roblox.com/docs/effects/beams
- https://create.roblox.com/docs/effects/trails
- https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter
