---
name: teleport-roblox-players-between-places
description: "Move Roblox players between places and servers: TeleportAsync, reserved servers, parties, queues and matchmaking, teleport data, saving before leaving, failed teleports, loading screens and access settings. Use for lobbies, dungeons, worlds with several places and match servers."
metadata:
  version: "1.0.0"
  tags: "roblox-teleport, roblox, places, reserved-server, matchmaking, dungeons, private-servers, queue"
  requires: "code-reading, code-editing"
  example-task: "Send a party from the lobby in my Roblox game into their own dungeon server and back again."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Teleport Roblox players between places

Every teleport costs loading time, and some players leave. Use several places for a reason: match servers, very large worlds, different server sizes. A door inside a place with streaming is faster.

## Way of a group

1. Check on the server: all there, right level, nobody already in a teleport.
2. **Save the profiles and release the session lock.** Otherwise the new server waits for the old one, or loads old data.
3. Teleport in **one** call, so that the group stays together.
4. On arrival load the profile and read the join data.
5. On failure: lock again, inform players, try again.

```lua
local HttpService = game:GetService("HttpService")
local TeleportService = game:GetService("TeleportService")

local function sendToDungeon(party: { Player }, dungeonPlaceId: number, dungeon: string): (boolean, string?)
	local options = Instance.new("TeleportOptions")
	options.ReservedServerId = HttpService:GenerateGUID(false) -- a new id makes a new server
	options:SetTeleportData({ dungeon = dungeon }) -- players can see and forge this

	for attempt = 1, 3 do
		local ok, err = pcall(function()
			TeleportService:TeleportAsync(dungeonPlaceId, party, options)
		end)
		if ok then
			return true, nil
		end
		warn("Teleport failed", attempt, err)
		task.wait(attempt * 2)
	end
	return false, "The dungeon is not available right now."
end
```

The **same** `ReservedServerId` leads later players to the same server. `ReserveServerAsync`, `ShouldReserveServer` and `TeleportToPrivateServer` in older examples are outdated.

A successful call does not mean that the player arrives. Listen to `TeleportService.TeleportInitFailed` (once per player), and try again with the options it gives, since these lead to the same server.

## Data on the way

Teleport data is only for harmless things: which door, chosen map, look of the loading screen. Coins, items, victories and rights belong in the profile. For matches, the lobby server stores the list of allowed players and the settings in a `MemoryStoreHashMap` under the
server id for some minutes, and the match server reads it. It then knows who may be there.

## Matchmaking

- **First look whether you need your own.** Roblox already distributes players, and weights and own signals (for example skill) can be set in the Creator Dashboard.
- **Own queue:** each server writes waiting groups to a `MemoryStoreQueue` or sorted map with an expiry time. Exactly one server puts matches together; a lock with a short expiry decides which. If it fails, another takes over.
- Widen the permitted skill difference with the waiting time. After a limit start with bots or a smaller match.
- Remove on cancel and leave. Never build a match with people who have gone.
- Show the time waited and let them do something in the meantime.

## Arrival

- Do not wait for all for ever: start after about 30 seconds with those who are there.
- Late ones and those thrown out come back with the same server id while the match is running.
- The way back goes to the start place, with the same group. An empty server ends by itself.
- `TeleportService:SetTeleportGui()` on the client before the teleport, and the same picture on arrival, so that it looks like one loading screen.

## Security

- Teleport only from the server. `TeleportService:Teleport()` on the client is outdated.
- Creator Dashboard, access control for places: *secure within universe only* for match and boss places, *fully open* if friends should be able to join anywhere.
- On arrival, check in the special place itself whether the player may be there, for example the level needed. Send others back.

## Test

Studio can test teleports between places of the same game in **Test** and **Team Test**, but only with `TeleportAsync`, and server ids behave differently there. Then test in a published test game: a group of four, one leaves at the moment of the teleport, a full server,
a place that does not start, death before leaving, joining again after a crash.

## Sources

- Roblox Creator Docs: [Teleport between places](https://create.roblox.com/docs/projects/teleport),
  [Teleport to private servers](https://create.roblox.com/docs/projects/teleport-private-servers),
  [Matchmaking](https://create.roblox.com/docs/matchmaking), [Memory stores](https://create.roblox.com/docs/cloud-services/memory-stores)
