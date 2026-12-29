---
name: add-roblox-particle-and-visual-effects
description: "use this when adding visual effects to a Roblox game with ParticleEmitter, Beam or Trail — parenting emitters to parts or attachments, setting Texture, Color (ColorSequence), Size and Transparency (NumberSequence), Lifetime, Speed, Rate and EmissionDirection, bursting particles with ParticleEmitter:Emit, drawing beams and trails between two Attachments, and keeping particle counts low for mobile (Partikel, Partikeleffekte, Beam, Trail, Schweif, Funken, Rauch, Roblox VFX)."
metadata:
  version: "1.0.0"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): effects/particle-emitters (parenting, EmissionDirection, texture, ColorSequence, lifetime max 20 seconds, speed, rate up to 400 per second and 100 on mobile, overdraw warning, rain example), effects/beams (two attachments, stops rendering if an attachment is removed, texture, color, transparency, width, curve), effects/trails (two attachments, attachment spacing sets width, lifetime, texture mode), reference/engine/classes/ParticleEmitter (Emit signature)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; visual results and performance on mobile were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, vfx, particle-emitter, beam, trail, effects, particles"
  example-task: "Add a spark burst when a pickup is collected, a glowing beam between two posts, and a trail behind a sword swing."
---
# Add Roblox particle and visual effects

## When to use / not
- Use when a game needs fire, smoke, sparks, rain, beams between points, or trails behind moving objects.
- Use when particles flicker or disappear on mobile, or a beam or trail does not render.
- Not for game-feel timing, celebration levels or pooling feedback across hits.
- Not for lighting, atmosphere or post-processing.
- Never make an effect the only signal for important gameplay information; some players reduce effects or play on low graphics quality.

## Steps
1. **Place the emitter:** parent a `ParticleEmitter` to an `Attachment` or a `BasePart`. On a `BasePart`, particles spawn randomly within the part's bounding box or shape, and `EmissionDirection` (`Enum.NormalId`) picks the emitting face. Rotating the parent part changes that direction; on an `Attachment`, rotate the attachment instead.
2. **Set appearance:** `Texture` is the image of each particle (PNG with transparency works well). `Color` takes a `ColorSequence`, constant or a gradient over the lifetime. `Size`, `Transparency` and `Squash` shape the particle.
3. **Set motion and timing:** `Lifetime` is in seconds; values above 20 are capped at 20. `Speed` is a `NumberRange` in studs per second chosen at emission; changing it does not affect active particles, while `Acceleration`, `Drag` and `VelocityInheritance` can. `Rate` is particles per second.
4. **Burst instead of streaming:** `emitter:Emit(particleCount)` instantly emits that many particles. For bursts, keep `Enabled = false` or `Rate = 0` and call `Emit`.
5. **Create a beam:** add two `Attachment`s and a `Beam`, then set `Beam.Attachment0` and `Beam.Attachment1` to different attachments. If either attachment is removed, the beam stops rendering. Adjust texture, color, transparency, width and curve.
6. **Create a trail:** insert two `Attachment`s and a `Trail` into the moving part and assign `Attachment0` and `Attachment1`. The distance between the attachments sets the trail width. `Lifetime` controls how long the trail remains.
7. **Respect limits:** one emitter creates up to 400 particles per second, 100 per second on mobile. Keep rates low and use size and other properties for the look. Overlapping transparent particles cost GPU time through overdraw, especially on mobile.
8. **Check quality levels:** particle quality can change with the player's graphics settings; review effects across quality levels.

## Pitfalls
- Setting `Lifetime` above 20 seconds and expecting longer particles.
- Expecting a `Speed` change to affect particles already emitted.
- Removing or forgetting one attachment of a beam or trail.
- Using high rates that exceed the mobile limit and flicker.
- Creating many overlapping transparent emitters.

```luau
--!strict
-- LocalScript: burst sparks from an attachment when called.
local function burst(attachment: Attachment, count: number)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Enabled = false
	emitter.Lifetime = NumberRange.new(0.4, 0.8)
	emitter.Speed = NumberRange.new(6, 10)
	emitter.Color = ColorSequence.new(Color3.fromRGB(255, 200, 0))
	emitter.Parent = attachment
	emitter:Emit(count)
	task.delay(1, function()
		emitter:Destroy()
	end)
end
```

Background, beam and trail examples and sources: [references/background.md](references/background.md).
