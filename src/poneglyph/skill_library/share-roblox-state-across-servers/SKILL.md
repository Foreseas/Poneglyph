---
name: share-roblox-state-across-servers
description: "Share data between Roblox servers: global leaderboards with OrderedDataStore, MemoryStore maps and queues, announcements with MessagingService, world events at the same time everywhere, limits, expiry and failure. Use for leaderboards, auctions, server lists, global counters and shared events. Not for player saves."
metadata:
  version: "1.0.0"
  tags: "roblox-cross-server, roblox, memorystore, messagingservice, global-leaderboard, ordereddatastore"
  requires: "code-reading, code-editing"
  example-task: "Add a global leaderboard and server-wide boss events across all servers of my Roblox game."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Share Roblox state across servers

First the cheapest way: **can all servers calculate it themselves?** Daily shop, weather, boss every 30 minutes and quests of the day need no exchange, only the same clock and the same seed:

```lua
local SLOT = 30 * 60

local function currentEvent(events: { string }): (string, number)
	local slot = os.time() // SLOT
	local rng = Random.new(slot)
	return events[rng:NextInteger(1, #events)], (slot + 1) * SLOT -- name and end as UTC time
end
```

## Otherwise choose

| Need | Service | Note |
| --- | --- | --- |
| Permanent ranking | `OrderedDataStore` | whole positive numbers only |
| Short-lived ranking, auction, server list | `MemoryStoreSortedMap` | sorted, expires |
| Looking up by key: match data, locks, counters | `MemoryStoreHashMap` | fast, expires |
| Waiting line, orders | `MemoryStoreQueue` | an item read is hidden from others for a while |
| "Something happened" to all running servers | `MessagingService` | may be lost, not stored |
| Player progress | `DataStoreService` with a session lock | not this skill |

Memory stores **always** expire (at most 45 days). What must not get lost belongs in a data store.

## Global leaderboard

- Write rarely: on leaving and every few minutes, only when the value has changed, not on every coin.
- One read per server and minute at most, with a random offset. Players see the stored list.
- Large values: store something like `math.floor(math.log10(value) * 1e6)` if the number exceeds the safe range, and convert it for display.
- Names: `Players:GetNameFromUserIdAsync` in `pcall`, keep results. An error for one name must not delete the board.
- Weekly board: put the week into the name of the store (`Wins_2026_52`), then there is nothing to reset.
- Show players their own value and place too, even if they are not in the top 100. An exact place far down is expensive; "top 10 %" is enough.
- Before writing, check whether the value is possible. A cheater in first place kills the board.

## Announcement

```lua
local MessagingService = game:GetService("MessagingService")

local function announce(kind: string, userId: number)
	local ok, err = pcall(function()
		MessagingService:PublishAsync("RareFinds", { kind = kind, userId = userId, at = os.time() })
	end)
	if not ok then
		warn("Announcement not sent", err) -- the game goes on without it
	end
end

pcall(function()
	MessagingService:SubscribeAsync("RareFinds", function(message)
		RareFindQueue.push(message.Data) -- collected and shown one after another
	end)
end)
```

Subscribe once per **server**, not per player. Send only rare events: a message goes to every server, and with 2,000 servers even "one per minute and server" is a flood. Text from players must be filtered before display.

## Changing together

`UpdateAsync` for everything several servers change (counter, auction bid). The function may run several times, so it only calculates and does nothing else. `GetAsync` followed by `SetAsync` loses changes.

A common counter with much traffic: each server collects and adds its sum every ten seconds, or use several partial counters that are added when reading.

**One server should do something:** acquire a lock in the hash map with `UpdateAsync` (only if empty) and an expiry of, for example, 30 seconds, and extend it while working. If the server dies, the lock expires.

## Limits

Requests for memory stores: about 1,000 + 120 × players per minute for the whole game; storage: 64 KB + 1.2 KB × players. `GetRangeAsync` counts each returned item. Calculate for the *smallest* number of players, because the quota is low at night. All in one sorted map means one
partition: with heavy load split it into several.

## When it fails

Every call in `pcall`, repeat with growing pauses, then show the last known state ("updated 3 minutes ago"). No cross-server service may stop the core game.

## Test

Two servers at the same time (published test game), a service that always reports errors, 10,000 invented entries, a change of day and week, an expired entry, the same request at the same moment.

## Sources

- Roblox Creator Docs: [Memory stores](https://create.roblox.com/docs/cloud-services/memory-stores),
  [Best practices](https://create.roblox.com/docs/cloud-services/memory-stores/best-practices),
  [Cross-server messaging](https://create.roblox.com/docs/cloud-services/cross-server-messaging)
- Leaderboard that continues without the service: [power-punch-simulator](https://github.com/LILRINO71/power-punch-simulator) (MIT)
