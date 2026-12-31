---
name: build-roblox-loading-screens
description: "Build a custom Roblox loading screen and start flow: script in ReplicatedFirst, removing the default screen, preloading only what is seen first, progress, waiting for player data, a time limit so nobody hangs, fade-out, and screens for teleports. Use for loading screens, intro menus, long join times and assets that pop in."
metadata:
  version: "1.0.0"
  tags: "roblox-loading-screen, roblox, replicatedfirst, preloadasync, contentprovider, intro-menu"
  requires: "code-reading, code-editing"
  example-task: "Add a loading screen with a progress bar to my Roblox game that waits until the player's data is ready."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox loading screens

A loading screen has two jobs: hide the half-loaded world and tell the player that something happens. It must never be the reason why a player cannot get in.

## Where it lives

- A `LocalScript` in `ReplicatedFirst` with the `ScreenGui` as its child. Content of `ReplicatedFirst` arrives before everything else.
- The script puts the gui into `PlayerGui` and calls `ReplicatedFirst:RemoveDefaultLoadingScreen()`.
- On the gui: `IgnoreGuiInset = true`, `ResetOnSpawn = false`, high `DisplayOrder`.
- Keep it light, for example one background, a logo, a bar and one line of text. What it shows and how it looks come from the request and the game's existing interface. A heavy loading screen has to load itself first.

## The script

The instance names (`LoadingGui`, `Background`, `Bar`, `Fill`, `Lobby`), the attribute `DataLoaded` and the times are this sample's placeholders. Use the gui the project already has, the model the player really sees first and the project's own signal for loaded data.

```lua
-- ReplicatedFirst.Loading (LocalScript), with a ScreenGui "LoadingGui" inside
local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local TweenService = game:GetService("TweenService")

-- example values; tune them for this game
local MIN_TIME = 1.5 -- avoids a flash
local MAX_TIME = 20 -- nobody waits longer than this
local FADE_TIME = 0.4

local player = Players.LocalPlayer
local gui = script:WaitForChild("LoadingGui")
local background = gui:WaitForChild("Background")
local fill = background:WaitForChild("Bar"):WaitForChild("Fill")
gui.Parent = player:WaitForChild("PlayerGui")
ReplicatedFirst:RemoveDefaultLoadingScreen()

local started = os.clock()
local finished = false

task.spawn(function()
	if not game:IsLoaded() then
		game.Loaded:Wait()
	end
	-- only what the player sees in the first seconds
	local assets = { workspace:WaitForChild("Lobby"), gui }
	local total, loaded = 0, 0
	for _, asset in assets do
		total += #asset:GetDescendants() + 1
	end
	ContentProvider:PreloadAsync(assets, function()
		loaded += 1
		fill.Size = UDim2.fromScale(math.min(loaded / total, 1), 1)
	end)
	-- the server sets this attribute when the save was read
	while not player:GetAttribute("DataLoaded") do
		task.wait(0.1)
	end
	finished = true
end)

while not finished and os.clock() - started < MAX_TIME do
	task.wait(0.1)
end
task.wait(math.max(0, MIN_TIME - (os.clock() - started)))

local fade = TweenService:Create(background, TweenInfo.new(FADE_TIME), { BackgroundTransparency = 1 })
fade:Play()
fade.Completed:Wait()
gui:Destroy()
```

The progress callback counts only assets that have content to load, so the bar is an estimate. That is fine; it has to move, not to be exact.

## Rules

- **Preload little.** `PreloadAsync` on the whole `Workspace` makes loading longer, not better. Pass what is seen and heard first, such as the spawn area, the first menu and the first sounds. Everything else loads while playing.
- **Always a time limit.** A broken asset or a data store that does not answer must not hold the player on the screen. After the limit let the player in and show a notice if data is missing.
- **The server decides when play starts.** Rounds and timers start when `Player.Presence` is `Connected` and the data is there, not when the client says it is done.
- **With streaming** the lobby model may not exist yet on the client. Use `WaitForChild` with a time limit, or make the lobby a persistent model.
- **Menus after loading:** if a "Play" menu follows, keep the camera on a nice view and spawn the character only after the click (`Players.CharacterAutoLoads = false`, then a remote that calls `LoadCharacterAsync` on the server).
- **Skip for returning players:** a second join on the same day does not need the logo animation again.

## Teleports

Between places of one game the default screen shows again. Pass your own gui to `TeleportService:SetTeleportGui(gui)` before the teleport, and in the target place read it with `TeleportService:GetArrivingTeleportGui()` in `ReplicatedFirst`, so the same picture stays until the new place is ready.

## Test

Clear the cache or use a slow network setting in Studio, join on a phone, join with a data store that fails (API access off), and check that the bar never goes backwards and the screen always closes.

## Sources

- Roblox Creator Docs: [Loading screens](https://create.roblox.com/docs/players/loading-screens),
  [ContentProvider](https://create.roblox.com/docs/reference/engine/classes/ContentProvider),
  [ReplicatedFirst](https://create.roblox.com/docs/reference/engine/classes/ReplicatedFirst),
  [Player](https://create.roblox.com/docs/reference/engine/classes/Player) (Presence)
