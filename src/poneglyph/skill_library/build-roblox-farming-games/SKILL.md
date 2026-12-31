---
name: build-roblox-farming-games
description: "Build a Roblox farming or garden game: plots, planting, growth computed from timestamps so that crops grow offline, harvest and regrowth, selling with changing prices, seed shops that restock on a shared clock, rare variants, tools and sprinklers, visiting and helping other farms, and saving. Use for farm, garden, plant and harvest games and crops that reset or grow wrong after rejoining."
metadata:
  version: "1.0.0"
  tags: "roblox-farming, roblox, garden-game, crops, offline-growth, harvest, seed-shop, plots"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox garden game where seeds grow over real time, also while the player is offline, and a seed shop restocks every five minutes."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game design practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox farming games

The pull of a farming game is the return visit: I planted something, and it will be ready when I come back. That only works if time is honest. Growth must be computed from clock times, never counted by a loop.

**What grows is the person's choice.** Crops, flowers, trees, mushrooms or animals, their names, grow times and prices come from the request and the existing project; so does the scope. The timestamp method is the core. The restocking shop, changing prices, rare variants, visiting, stealing and events are parts to build when they were asked for. Where a time or price is not given, set one that fits this game's pace and name it in your answer. The crop names and numbers in the samples are placeholders.

## The loop

Buy seeds → plant → wait (do something else) → harvest → sell → buy better seeds and more space. As a rule of thumb, short crops (30 seconds to 2 minutes) carry the first session and long ones (hours) are the reason to return tomorrow.

## Growth from timestamps

Store when a crop was planted, not how far it is.

```lua
-- Shared module
-- Example config: placeholder names and values.
local Crops = {
	FastCrop = { growTime = 60, stages = 3, sell = 12, regrows = false },
	SlowCrop = { growTime = 600, stages = 4, sell = 90, regrows = true, regrowTime = 240 },
}

local Growth = {}

function Growth.progress(kind: string, plantedAt: number, now: number, speed: number): number
	local crop = Crops[kind]
	return math.clamp((now - plantedAt) * speed / crop.growTime, 0, 1)
end

function Growth.stage(kind: string, progress: number): number
	local crop = Crops[kind]
	return math.min(crop.stages, math.floor(progress * crop.stages) + 1)
end

return Growth
```

- `now` is server time: `os.time()` on the server, or `workspace:GetServerTimeNow()` where client and server must agree.
- A saved plot holds `{ kind, plantedAt, cell, variant }` per crop. After a rejoin the same formula gives the right stage. Nothing has to run while the player is away.
- Things that speed growth (fertiliser, sprinklers, weather) are harder: if speed changes over time, the timestamp alone is not enough. Either apply a boost by moving `plantedAt` earlier at the moment of use, or store progress plus "last updated" and advance it whenever speed changes and when loading.
- Cap offline growth if the economy needs it (for example "grows for up to 12 hours while you are away"), and say so to the player.
- The server checks ripeness at harvest with the same formula. The client only draws.

## Drawing crops

- The client computes the stage and swaps the model or scales it. Check a few times per second, not per frame; for long crops a scale tween between checks looks alive.
- One model per stage, reused. Hundreds of unique crops on many plots are the performance risk of this genre.
- Ripe crops need a clear sign: colour, sparkle, a bounce.
- With many crops per plot, draw only the plots near the player in full.

## Plots and tools

- The usual model is one plot per player, assigned on join and cleared on leave. A shared field or a single-player garden are other models. Planting uses grid cells; the server checks ownership, a free cell and the seed in the inventory.
- Tools give the hands something to do. Possible ones: a watering can (speeds up one crop), a sprinkler (speeds an area for a time), a shovel (remove), a harvest tool with a larger reach as an upgrade.
- Harvest by walking up and holding a prompt, later by a tool that collects in an area. The upgrade from picking one by one to sweeping a field is the genre's best reward.
- A carry limit sends the player to the market; raise it with upgrades.

## Selling and prices

- A market stall buys everything. Fixed prices are enough for a simple game. Prices per crop can also drift on a shared clock so that timing a sale is a small decision.
- Compute changing prices from the time, not from server state, so that all servers agree: a seeded random number from `math.floor(os.time() / PERIOD)` gives the same value everywhere for one period (for example 300 seconds).
- Rare variants, such as a golden or giant version, roll at planting or at ripening on the server and sell for a multiple. Showing them off on the plot is half their value.

## The seed shop

A plain shop with fixed stock works. A shop that restocks on a timer with random stock is the variant that brings players back every few minutes:

```lua
local RESTOCK_SECONDS = 300 -- example value

local function stockFor(period: number): { [string]: number }
	local rng = Random.new(period) -- same stock on every server
	local stock = {}
	for _, entry in SeedList do -- an array, so every server goes through it in the same order
		if rng:NextNumber() < entry.chance then
			stock[entry.name] = rng:NextInteger(entry.min, entry.max)
		end
	end
	return stock
end

local period = math.floor(os.time() / RESTOCK_SECONDS)
```

- Stock is per player: each player can buy the listed amount in this period. Store what they bought with the period number.
- Show the countdown to the next restock. Rare seeds appear seldom and are the talk of the server.
- If rare seeds or the restock itself can be bought with Robux, the rules for paid random items apply.

## Other players

Separate features; add the ones that were asked for.

- Visiting farms is content: walk over, look, compare.
- Helping: watering a friend's crops gives both a small bonus, a few times per day.
- Stealing is a strong, risky feature. If the person wants it, make it opt-in or limited (only ripe crops, only a share, a lock the owner can buy with in-game money), and protect new players.
- Gifts and trading of crops need the trade safety rules.

## Economy

Plan by time. Starting points to tune: seeds cost about a third to a half of what the crop sells for; each tier's best crop earns about 1.5 to 2 times more per minute of attention than the last. Expanding the plot is the usual main sink. Compute income per hour for an active and for a returning player and make sure neither waiting nor clicking is useless.

## Events

Optional: weather that changes growth for a few minutes on all servers at once, seasonal seeds, a harvest contest. Drive them from the shared clock or from a config, so that every server shows the same.

## Sources

- Roblox Creator Docs: [Workspace](https://create.roblox.com/docs/reference/engine/classes/Workspace) (GetServerTimeNow),
  [Random](https://create.roblox.com/docs/reference/engine/datatypes/Random),
  [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items),
  [Experience configs](https://create.roblox.com/docs/production/configs),
  [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox)
