---
name: handle-roblox-player-and-character-lifecycle
description: "Handle joining, loading, spawning, dying, respawning and leaving in a Roblox game without lost events: PlayerAdded for players who are already there, Player.Presence, CharacterAdded order, what resets on respawn, own spawn control, PlayerRemoving and BindToClose. Use when code works for the first spawn only, misses early players or loses state on death."
metadata:
  version: "1.0.0"
  tags: "roblox-player-lifecycle, roblox, playeradded, characteradded, respawn, bindtoclose, presence"
  requires: "code-reading, code-editing"
  example-task: "My Roblox script gives the player a speed boost, but after the first death it is gone."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio"
---

# Handle the Roblox player and character lifecycle

Most "it works only sometimes" bugs in Roblox come from one of three moments: a player who was there before the script connected, a character that is not ready yet, and a server that closes before the data is saved.

## The order of events

1. `Players.PlayerAdded` fires. The player object exists, the device may still be loading.
2. `Player.Presence` changes from `Loading` to `Connected`: the device has loaded the game and a possible pre-roll ad has ended.
3. `Player.CharacterAdded` fires for every spawn, also after each death.
4. `Humanoid.Died`, then `Player.CharacterRemoving`, then after `Players.RespawnTime` a new character.
5. `Players.PlayerRemoving` fires when the player leaves. The character may already be gone.
6. `game:BindToClose()` callbacks run when the server shuts down, with about 30 seconds for all of them.

## The pattern that misses nobody

```lua
local Players = game:GetService("Players")

local function onCharacterAdded(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	humanoid.Died:Once(function()
		print(player.Name, "died")
	end)
end

local function onPlayerAdded(player: Player)
	player.CharacterAdded:Connect(function(character)
		onCharacterAdded(player, character)
	end)
	if player.Character then
		onCharacterAdded(player, player.Character)
	end
end

Players.PlayerAdded:Connect(onPlayerAdded)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayerAdded, player)
end
```

Connect first, then handle what is already there. The loop at the end matters in Studio, where your own player often joins before the script runs.

## Wait until the player can really play

Rounds, timers and tutorials must not start on `PlayerAdded`. On phones a video ad can play while the game loads.

```lua
local function whenConnected(player: Player, callback: () -> ())
	if player.Presence == Enum.PlayerPresence.Connected then
		callback()
		return
	end
	local connection
	connection = player:GetPropertyChangedSignal("Presence"):Connect(function()
		if player.Presence == Enum.PlayerPresence.Connected then
			connection:Disconnect()
			callback()
		end
	end)
end
```

`Connected` does not mean that assets or streamed parts are there, and the first character can arrive later. If the start must be exact, set `Players.CharacterAutoLoads = false` and call `player:LoadCharacterAsync()` yourself once the player is connected and the data is loaded.

## What a respawn resets

| Gone with the old character | Stays |
| --- | --- |
| Everything inside the character: scripts, attributes, welds, effects | Attributes and values on the `Player` |
| Humanoid properties such as `WalkSpeed`, `MaxHealth` | `leaderstats`, your server tables |
| Tools in the `Backpack` (refilled from `StarterGear`) | ScreenGuis with `ResetOnSpawn = false` |
| ScreenGuis with `ResetOnSpawn = true`, LocalScripts in `StarterCharacterScripts` | LocalScripts in `StarterPlayerScripts` |

So: keep lasting state on the player or in a server table, and apply it again in `onCharacterAdded`. Never store it only in the character.

When `CharacterAdded` fires, the character is not yet in `Workspace` and not yet at the spawn. If you need that, wait once: `if not character:IsDescendantOf(workspace) then character.AncestryChanged:Wait() end`. For clothes and accessories wait for `player.CharacterAppearanceLoaded`.

## Leaving and shutdown

- In `PlayerRemoving`: save, release locks, remove the player from every table and round. A table with the player as key that is never cleared grows for the whole life of the server.
- Do not read the character there. Keep what you need (position, health) in your own state while the player is alive.
- In `BindToClose`: save all remaining players in parallel with `task.spawn` and wait for all of them. One after the other is too slow for 30 seconds.
- Connections on the player or character end when the instance is destroyed. Connections on services that you made per player do not; disconnect them yourself.

## Test

Join as first player in Studio, die three times in a row, reset during a round, leave during saving, stop the server with players inside, start a test with two clients, and use "Show Preroll Ad" in the Player Emulator.

## Sources

- Roblox Creator Docs: [Player](https://create.roblox.com/docs/reference/engine/classes/Player) (Presence, LoadCharacterAsync, character loading order),
  [Players](https://create.roblox.com/docs/reference/engine/classes/Players),
  [Script types and locations](https://create.roblox.com/docs/scripting/locations)
