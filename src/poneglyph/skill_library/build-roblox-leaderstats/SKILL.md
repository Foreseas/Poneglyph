---
name: build-roblox-leaderstats
description: "use this when showing per-player session stats in the built-in Roblox player list — creating the lowercase leaderstats folder on each Player, adding IntValue, NumberValue or StringValue stats, updating stat Value from the server, ordering columns with IsPrimary and Priority, hiding the player list with StarterGui:SetCoreGuiEnabled, and knowing how the Here view differs from the persistent Friends and Global views (Bestenliste, Spielerliste, leaderstats, Punktestand, Statistik, Rangliste im Spiel)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): players/leaderboards (Here/Friends/Global views, leaderstats folder must be all lowercase, value objects and Value property, updating stats, order by insertion, IsPrimary BoolValue, Priority NumberValue default 0, IsPrimary precedence, hiding with SetCoreGuiEnabled from a client script, persistent views from a registered ordered data store), reference/engine/classes/StarterGui. 2026-12-29: setup skips a player who already has leaderstats. Pickup example checks a living character of that player and proximity before crediting."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; the player list display and column order were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, leaderstats, leaderboard, player-list, stats, score, session"
  example-task: "Show Gold and Wins for every player in the player list, put Wins first, and increase Gold on the server when a player collects a coin."
---
# Build Roblox leaderstats

## When to use / not
- Use when each player's current score, coins, wins or other session stats should appear in the built-in player list.
- Use when a player does not appear in the list, a stat shows the wrong value, or columns appear in the wrong order.
- Not for persistent all-time or seasonal global leaderboards stored in an OrderedDataStore.
- Not for saving player data between sessions.
- Never let the client change leaderstats values that matter for rewards; update them from server scripts.

## Steps
1. **Know the views:** the built-in leaderboard in the PlayerList has **Here**, **Friends** and **Global**. **Here** shows session rankings for players in the current server from `leaderstats`. **Friends** and **Global** show persistent rankings from an ordered data store registered in Creator Hub.
2. **Create the folder:** in a server `Script`, connect `Players.PlayerAdded`, create a `Folder`, name it exactly `leaderstats` in all lowercase letters, and parent it to the player. With any other spelling, the player is not added to the leaderboard.
3. **Add stats:** create value objects such as `IntValue`, `NumberValue` or `StringValue`, set `Name` to the column title, set `Value`, and parent them to the `leaderstats` folder. Change values only through the `Value` property.
4. **Update stats:** change `stat.Value` on the server when something happens, for example when a player collects a pickup. Find the player from a touched character with `Players:GetPlayerFromCharacter`.
5. **Order columns:** stats appear in the order they are added. A child `BoolValue` named `IsPrimary` set to true puts a stat first. A child `NumberValue` named `Priority` orders stats by integer, higher first; stats without it have priority 0. `IsPrimary` takes precedence over `Priority`; if several stats are primary, their `Priority` decides.
6. **Hide the list when needed:** call `StarterGui:SetCoreGuiEnabled()` from a client script to hide the player list, for example on a menu screen or during a cutscene.
7. **Add persistence separately:** to fill **Friends** and **Global**, write one numeric score per player to an ordered data store from the server and register it in Creator Hub. Several leaderboards can be configured, but only one can be active at a time.

## Pitfalls
- Naming the folder `Leaderstats` or `leaderStats`; it must be all lowercase.
- Setting the value object itself instead of its `Value` property.
- Expecting leaderstats to persist after the player leaves.
- Changing stats from a LocalScript and expecting other players or the server to see a trusted value.
- Expecting **Friends** or **Global** to show values that only exist in leaderstats.

```luau
--!strict
-- Script in ServerScriptService: leaderstats with Wins first, then Gold.
local Players = game:GetService("Players")

local function makeStat(parent: Folder, name: string, value: number): IntValue
	local stat = Instance.new("IntValue")
	stat.Name = name
	stat.Value = value
	stat.Parent = parent
	return stat
end

local function onPlayerAdded(player: Player)
	if player:FindFirstChild("leaderstats") then
		return
	end
	local leaderstats = Instance.new("Folder")
	leaderstats.Name = "leaderstats"

	local wins = makeStat(leaderstats, "Wins", 0)
	local primary = Instance.new("BoolValue")
	primary.Name = "IsPrimary"
	primary.Value = true
	primary.Parent = wins

	local gold = makeStat(leaderstats, "Gold", 0)
	local priority = Instance.new("NumberValue")
	priority.Name = "Priority"
	priority.Value = 1
	priority.Parent = gold

	leaderstats.Parent = player
end

Players.PlayerAdded:Connect(onPlayerAdded)
for _, player in Players:GetPlayers() do
	onPlayerAdded(player)
end
```

Background, pickup example and sources: [references/background.md](references/background.md).
