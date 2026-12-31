---
name: build-roblox-settings-menus
description: "Build a settings menu for a Roblox game: which options players really need, settings as one table with defaults and limits, applying them on the client, saving them with the player's data through the server, sliders and toggles that work with touch and gamepad, and settings such as music volume, effects, camera shake, sensitivity and hiding other players. Use for options screens and preferences that are lost on rejoin."
metadata:
  version: "1.0.0"
  tags: "roblox-settings-menu, roblox, options, preferences, volume-slider, graphics-options, accessibility"
  requires: "code-reading, code-editing"
  example-task: "Add a settings menu to my Roblox game with music and sound volume, reduced effects and camera sensitivity that are saved."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game development practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox settings menus

Roblox already has settings for graphics quality, master volume and camera mode in its own menu. Your menu is for what only your game knows: its music, its effects, its crowd.

## Which settings

The table lists candidates. Include a setting only if the game has the system it controls and the person wants it: a game without pets needs no pet toggle.

| Setting | Type | Why |
| --- | --- | --- |
| Music volume, effects volume | slider 0 to 1 | the most used setting of all; many play with their own music |
| Reduced effects | toggle | weak phones and players sensitive to flashes |
| Camera shake | toggle or slider | motion sickness |
| Hide other players or their pets | toggle | crowded servers, frame rate |
| Camera or aim sensitivity | slider | shooters and anything with aiming |
| Show damage numbers, tips, chat during rounds | toggles | clutter |
| Trade and friend requests | toggle | players who do not want to be asked |

Leave out what nobody changes. A few settings in clear groups are better than thirty.

## One definition

```lua
-- ReplicatedStorage.SettingsDefinition (example entries and defaults; list the settings this game needs)
return {
	MusicVolume = { kind = "slider", default = 0.6, min = 0, max = 1 },
	EffectsVolume = { kind = "slider", default = 0.8, min = 0, max = 1 },
	ReducedEffects = { kind = "toggle", default = false },
	CameraShake = { kind = "toggle", default = true },
	HideOtherPets = { kind = "toggle", default = false },
	AllowTradeRequests = { kind = "toggle", default = true, serverSide = true },
}
```

The menu, the defaults, the checks on the server and the save all read this table. Adding a setting is one line plus the code that uses it.

## Flow

1. On join the server sends the saved values; missing ones take the default. The client applies all of them before the loading screen ends.
2. The player changes a value. The client applies it at once.
3. The client sends the value to the server, at most once per second per setting or when the menu closes. A slider that sends on every pixel of movement floods the remote.
4. The server checks and stores it in the player's data.

```lua
-- Server
local Definition = require(game:GetService("ReplicatedStorage").SettingsDefinition)

setSettingRemote.OnServerEvent:Connect(function(player: Player, name: unknown, value: unknown)
	if typeof(name) ~= "string" then
		return
	end
	local definition = Definition[name]
	local profile = getProfile(player) -- the project's own loaded player data
	if not definition or not profile then
		return
	end
	if definition.kind == "toggle" and typeof(value) == "boolean" then
		profile.settings[name] = value
	elseif definition.kind == "slider" and typeof(value) == "number" and value == value then
		profile.settings[name] = math.clamp(value, definition.min, definition.max)
	else
		return
	end
	if definition.serverSide then
		player:SetAttribute(name, profile.settings[name])
	end
end)
```

`value == value` is false for NaN, which would otherwise pass a number check and break the save. Settings the server must respect (trade requests) are published as attributes; purely local ones never need to be known by other code on the server.

## Applying

- **Volume:** route music and effects through two groups and set their volume. With the audio API these are `AudioFader` objects in the wire chain; with `Sound` objects, two `SoundGroup`s.
- **Reduced effects:** one flag that the effect code checks before emitting particles, shaking the camera or flashing the screen.
- **Hide others:** on the client set `LocalTransparencyModifier` on other characters' parts or skip creating their pet models. Never change it on the server.
- **Sensitivity:** multiply your own camera or aim input. For the default camera use `UserGameSettings.MouseSensitivity` only if you accept that it changes the player's Roblox setting.
- Keep a small client module `Settings.get(name)` with a changed signal, so that systems do not read the interface.

## The menu

- Sliders: the drag area is at least 44 pixels high. Support dragging, tapping on the bar and, for gamepad and keyboard, left and right in steps of 5 %. Show the number.
- Toggles: the whole row is the button. State by position and colour, not colour alone.
- With more than a handful, group them under headings (for example Sound, Display, Controls, Social). One scrolling column works on every screen.
- Changes apply at once; there is no "Apply" button. A "Reset to default" per group is enough.
- Open with a visible gear button and with the gamepad's menu button. Closing returns focus to the game.
- Play a test sound when the effects slider is released, so the player hears the level.

## First-time defaults

Pick defaults by device where it helps: reduced effects on by default when the device is weak is a kind choice. Decide once at first join and then save, so that the player's own change is never overwritten.

## Sources

- Roblox Creator Docs: [Audio objects](https://create.roblox.com/docs/audio/objects),
  [Sound groups](https://create.roblox.com/docs/sound/groups),
  [Input](https://create.roblox.com/docs/input),
  [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
