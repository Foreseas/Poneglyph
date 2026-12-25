---
name: add-roblox-game-feel
description: "Make actions and rewards in a Roblox game feel good: world reaction, popup, sound, camera and HUD response on every hit or pickup, staged reveals for eggs and rare drops, celebrations by importance, cheap client effects and reduced motion. Use when a game works but feels flat, dull or cheap. Not for menu layout."
metadata:
  version: "1.0.0"
  tags: "roblox-game-feel, roblox, juice, visual-effects, particles, feedback, rewards"
  requires: "code-reading, code-editing"
  example-task: "Hitting, collecting and levelling up in my Roblox game feels flat. Make it satisfying."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Add Roblox game feel

Cheap copies of successful games usually have the same mechanics and lack the feedback. Every number should arrive as an event the player sees and hears.

## Every action answers in at least three ways

| Channel | Hit | Pickup | Gain |
| --- | --- | --- | --- |
| World | target squashes to 0.85 and springs back, debris | item sinks, shrinks, flies to the player | plate, tree or base visibly changes |
| Popup | damage number with small random tilt | "+5" at the source | coins fly to the counter |
| Sound | impact, pitch varied 0.92 to 1.08 | soft click | tick that rises in pitch |
| Camera | tiny shake, 0.1 s | none | FOV +5 on big moments |
| HUD | health bar reacts | slot flashes | counter pops to 1.12 and back |

White flash on a hit: a `Highlight` for about 0.12 seconds. Do not shake the camera for ordinary hits; it tires people and makes some sick.

**Let the counter wait** until the coins have landed. The player then sees where the number comes from. Between 5 and 18 coins is enough, also for a million.

## Size the celebration

| Level | Event | Treatment |
| --- | --- | --- |
| 0 | every action | popup, click, small reaction |
| 1 | purchase, small goal | short message, counter pop, sound |
| 2 | level up, round won, new item | banner for a second, own sound, sparkle |
| 3 | evolution, rebirth, new area | takes the screen for 2 to 5 seconds |
| 4 | very rare find | longer, and the server hears about it |

If common events get level 3 effects, nothing is special any more. Derive the level from the odds instead of deciding by hand.

## Staged reveal for eggs, chests and rare drops

**Expectation, build-up, burst, show, facts, collect.** For example: three shakes with rising pitch, a short stop, burst in the rarity colour, model turns for two seconds, then name,
rarity, odds and value. Sound tells the player that it is big before the picture does. Keep it at about 2 seconds for common results and allow skipping from the second time on.

The server has decided the result **before** the show starts. The animation only plays what was decided, and a player who leaves in the middle keeps the reward.

## Build it on the client

The server sends one short message about what happened; every client creates its own effects. Effects created by the server arrive late and cost bandwidth.

```lua
-- LocalScript
local Debris = game:GetService("Debris")
local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")

local FLASH = TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

local function playHit(model: Model, position: Vector3, burstTemplate: Attachment)
	local flash = Instance.new("Highlight")
	flash.FillColor = Color3.new(1, 1, 1)
	flash.FillTransparency = 0.3
	flash.OutlineTransparency = 1
	flash.Adornee = model
	flash.Parent = model
	TweenService:Create(flash, FLASH, { FillTransparency = 1 }):Play()
	Debris:AddItem(flash, 0.2)

	if GuiService.ReducedMotionEnabled then
		return -- flash and sound remain, particles and shaking do not
	end
	local burst = burstTemplate:Clone()
	burst.Parent = workspace.Terrain
	burst.WorldCFrame = CFrame.new(position)
	for _, emitter in burst:GetChildren() do
		if emitter:IsA("ParticleEmitter") then
			emitter:Emit(emitter:GetAttribute("EmitCount") or 12)
		end
	end
	Debris:AddItem(burst, 2)
end
```

- `Emit(n)` with `Enabled = false` gives a burst. Permanently enabled emitters cost frame rate.
- Easing: Back for popping up, Quad for moving, Elastic only for rare moments. Things appear in 0.15 to 0.35 seconds and disappear faster.
- Reuse sounds, popups and particles from a pool, and limit how many start per frame. With 30 hits a second, bundle the numbers.
- Test at the lowest graphics level on a phone. The hit must remain readable without particles.

## Done when

The main action is fun for 30 seconds with rewards switched off, somebody with the sound off and somebody with closed eyes can both tell whether they hit, and the frame rate holds on a weak phone.

## Sources

- Roblox Creator Docs: [Particle emitters](https://create.roblox.com/docs/effects/particle-emitters),
  [Highlighting](https://create.roblox.com/docs/effects/highlighting), [Accessibility](https://create.roblox.com/docs/production/publishing/accessibility)
- Comparison of feedback and reveals in 16 successful games by the author of [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain).
  The timings above are starting points from there, not laws
