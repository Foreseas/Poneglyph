---
name: light-roblox-environments
description: "Light Roblox places and set their mood: lighting style, time of day, ambient colours, atmosphere, sky, lamps, post-processing, day and night, zones and readable results on weak phones. Use for flat, too dark or grey maps, horror mood, sunsets and indoor light. Not for map layout."
metadata:
  version: "1.0.0"
  tags: "roblox-lighting, roblox, atmosphere, post-processing, day-night, skybox, terrain"
  requires: "code-reading, code-editing"
  example-task: "My Roblox map looks flat and grey. Give it a warm evening mood that still runs on phones."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Light Roblox environments

Light directs the eye: the goal is bright and warm, the surroundings are calm. Only then comes mood.

## Order

1. **Choose the mood in one sentence** and collect two or three pictures. "Warm evening after rain" decides more than any number.
2. **Sun:** `Lighting.ClockTime` and `GeographicLatitude` set height and direction. Side light from 7 to 9 or 16 to 18 o'clock shows shapes, midday looks flat but is readable.
3. **Base colours:** `Ambient` for indoors, `OutdoorAmbient` for outdoors. Never pure grey: a little blue in the shade against warm sun gives depth at once.
4. **Atmosphere:** an `Atmosphere` object with density of about 0.25 to 0.35 separates near and far. The colour matches the sky.
5. **Lamps** only where a lamp is visible, or where you want to lead somebody.
6. **Post-processing last,** and little of it.

Change one thing at a time, and always look from the player's eye height, not from above.

## Settings

| | Bright and friendly | Evening | Horror |
| --- | --- | --- | --- |
| `LightingStyle` | `Soft` | `Realistic` or `Soft` | `Realistic` |
| `ClockTime` | 13 to 15 | 17.5 | 0 |
| `OutdoorAmbient` | light blue-grey | violet | dark blue |
| Atmosphere density | 0.25 | 0.35 | 0.45 and more |
| Saturation (`ColorCorrectionEffect`) | +0.1 to +0.2 | +0.05 | -0.1 to -0.3 |
| `BloomEffect` | only for shining things, high threshold | soft | almost none |

Starting points, not rules. `PrioritizeLightingQuality` decides whether weak devices keep shadows (on) or viewing distance (off); large maps usually need distance.

## Lamps

- `PointLight` for bulbs, `SpotLight` for cones, `SurfaceLight` for windows and screens. Range as small as possible, at most 120 studs.
- `Shadows` only for the few important ones. Each shadow light costs, moving ones most.
- Make the lamp itself from `Neon` so that the source is visible, and give the light the same colour.
- Warm (255, 200, 140) for living, cold (190, 215, 255) for laboratories. Two colours of light per room are enough.
- A light that flickers irregularly attracts attention, so use it only where something is happening. No fast flashing on the whole screen, because it can trigger seizures.

## Areas and time of day

Switch on the **client**, otherwise the light changes for all. Keep a table per area and move with `TweenService` for two to three seconds:

```lua
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local MOODS = {
	Meadow = { ClockTime = 14, OutdoorAmbient = Color3.fromRGB(128, 140, 160) },
	Cave = { ClockTime = 14, OutdoorAmbient = Color3.fromRGB(35, 40, 60) },
}

local function enter(zone: string)
	TweenService:Create(Lighting, TweenInfo.new(2.5, Enum.EasingStyle.Sine), MOODS[zone]):Play()
end
```

For day and night the server moves `ClockTime` in small steps, for example ten times a second, or every client calculates it from `workspace:GetServerTimeNow()`. Night must stay playable: moonlight, windows, glowing ways.

## Readable on every device

- At low graphics levels shadows, bloom and depth of field are reduced or missing. Look at the lowest level: are way, enemy and goal still visible?
- Phones in daylight need more contrast. If a scene only works in a dark room, it is too dark.
- Do not control visibility through darkness if it matters for fairness, because players can brighten their screen.
- Interactive things differ from the background by brightness **and** colour or outline.

## When it looks wrong

Flat: side sun, coloured shade, atmosphere. Greasy: less bloom, less saturation, `EnvironmentSpecularScale` down. Interiors too bright: `Ambient` down, close gaps in roof and walls, thicker walls. Grey fog: density down or a colour from the sky.

## Sources

- Roblox Creator Docs: [Global lighting](https://create.roblox.com/docs/environment/lighting),
  [Atmosphere](https://create.roblox.com/docs/environment/atmosphere),
  [Post-processing effects](https://create.roblox.com/docs/environment/post-processing-effects),
  [Light sources](https://create.roblox.com/docs/effects/light-sources)
- Values for bright maps: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
