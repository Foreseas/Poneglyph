---
name: add-roblox-audio
description: "Add music, sound effects, ambience and voice to a Roblox game: audio objects with wires, 2D and 3D sound, music that follows the situation, mixing, sound pools, volume settings and rights. Use for sound design, music systems, footsteps and sounds that are too loud, late or missing."
metadata:
  version: "1.0.0"
  tags: "roblox-audio, roblox, music, sound-effects, sound-design, audioplayer, audioemitter"
  requires: "code-reading, code-editing"
  example-task: "Add music, footsteps and 3D sounds to my Roblox game with volume settings."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Add Roblox audio

Sound is half of the feedback, but many phone players have it off. So nothing important may exist only as a sound, and nothing may annoy after ten minutes.

## Plan the layers

| Layer | Examples | Loudness |
| --- | --- | --- |
| Feedback | hit, coin, button, error | clearest |
| Danger | steps of the monster, warning | above music |
| World | wind, fountain, crowd | low, in the room |
| Music | base, fight, shop | below everything else |

Make a list: action, sound, length, 2D or 3D, how often. Whatever happens several times per second must be short and soft.

## The objects

New projects use audio objects; `Sound`, `SoundGroup` and `SoundEffect` still work, but the docs advise against them for new work. Do not mix both in one system.

- **2D** (music, interface): `AudioPlayer` → `Wire` → `AudioDeviceOutput`.
- **3D** (things in the world): `AudioPlayer` → `Wire` → `AudioEmitter` at the part. A listener takes it up; set `SoundService.DefaultListenerLocation` to `Camera` or `Character`, and the output is connected for you.
- **Groups and effects:** put an `AudioFader`, `AudioEqualizer`, `AudioReverb` or `AudioCompressor` between. One fader each for music, effects and voice gives you the volume settings.

```lua
-- LocalScript: a channel with its own volume
local SoundService = game:GetService("SoundService")

local function connect(from: Instance, to: Instance)
	local wire = Instance.new("Wire")
	wire.SourceInstance = from
	wire.TargetInstance = to
	wire.Parent = to
end

local output = Instance.new("AudioDeviceOutput")
output.Parent = SoundService

local musicFader = Instance.new("AudioFader")
musicFader.Volume = 0.4 -- controlled by the settings menu
musicFader.Parent = SoundService
connect(musicFader, output)

local music = Instance.new("AudioPlayer")
music.Asset = "rbxassetid://0" -- your own or licensed music
music.Looping = true
music.Parent = SoundService
connect(music, musicFader)
music:Play()
```

## Playing effects

- **On the client, at once.** Do not wait for the server when your own player acts. For others the server's message starts the sound.
- **Vary** pitch between about 0.92 and 1.08 and rotate three to five recordings, or steps and shots sound like a machine.
- **Pool and limit:** reuse players, a maximum of about five of the same sound at a time, at least 30 ms between two starts.
- **Chains** rise in pitch: each further coin a little higher, with an upper limit.
- **Preload** the first sounds with `ContentProvider:PreloadAsync`.
- Steps depend on `Humanoid.FloorMaterial` and speed, best triggered by markers in the walking animation.

## Music by situation

One module knows the present situation (calm, fight, boss, shop) and crossfades over 1.5 to 4 seconds. Two rules prevent chaos: only this module starts music, and a fight must be over for some seconds before it goes back. Let the music fall silent sometimes;
quiet makes the next moment stronger.

## Distance

Near things clear, far things silent: set the curve with `SetDistanceAttenuation` for each kind. An explosion carries 200 studs, a campfire 25. Sound behind walls softer: use an equalizer with fewer highs, or the acoustic simulation of the emitters after testing it on weak phones.

## Rights and settings

Use only sounds from the Creator Store, your own or licensed ones. Songs from the internet are removed and may cost you the account. Check that the audio may be used in your game (permissions), otherwise it stays silent for players although it works for you.

Settings: separate sliders for music and effects, saved, effective at once. Show important sounds as a picture too, for example a direction mark for steps.

## Test

Phone speaker, headphones, sound off. Twenty players at once. Ten minutes in the same place: what gets on your nerves? Take that out.

## Sources

- Roblox Creator Docs: [Audio objects](https://create.roblox.com/docs/audio/objects), [Audio effects](https://create.roblox.com/docs/audio/effects),
  [Audio assets](https://create.roblox.com/docs/audio/assets)
- Pools, variation and music by situation: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
