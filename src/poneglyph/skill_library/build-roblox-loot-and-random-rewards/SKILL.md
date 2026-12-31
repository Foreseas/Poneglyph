---
name: build-roblox-loot-and-random-rewards
description: "Build loot tables, drops, crates, spins and other random rewards in Roblox: weighted rolls on the server, luck that changes odds correctly, pity counters, loot per player, duplicates, shown odds, simulation of thousands of rolls, and the PolicyService check and odds display required for paid random items. Use for enemy drops, chests, eggs, gacha and wheels."
metadata:
  version: "1.0.0"
  tags: "roblox-loot, roblox, loot-table, drop-rates, gacha, pity, paid-random-items, policyservice, crates"
  requires: "code-reading, code-editing"
  example-task: "Add a crate to my Roblox game that gives a random item with rarities, a luck boost and shown odds."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game design practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox loot and random rewards

Random rewards are exciting when they are honest and bounded: the server rolls, the odds are visible, and bad luck has an end.

Tables, rarity names, weights and whether the game has luck, pity or world drops come from the person's request and the game's existing items. Build only those parts. The rules for paid random items apply whenever Robux are involved.

## Weighted roll

```lua
-- Server module
local Loot = {}

local rng = Random.new()
local BASE_RARITY = "Common" -- placeholder: the rarity that luck does not raise, in this game's own naming

export type Entry = { id: string, weight: number, rarity: string }

function Loot.roll(entries: { Entry }, luck: number?): Entry
	local total = 0
	local weights = table.create(#entries)
	for index, entry in entries do
		local weight = entry.weight
		if luck and entry.rarity ~= BASE_RARITY then
			weight *= luck -- luck raises everything above the base rarity
		end
		weights[index] = weight
		total += weight
	end
	local pick = rng:NextNumber() * total
	for index, entry in entries do
		pick -= weights[index]
		if pick <= 0 then
			return entry
		end
	end
	return entries[#entries]
end

function Loot.odds(entries: { Entry }, luck: number?): { [string]: number }
	local total = 0
	local result = {}
	for _, entry in entries do
		local weight = entry.weight * (if luck and entry.rarity ~= BASE_RARITY then luck else 1)
		result[entry.id] = weight
		total += weight
	end
	for id, weight in result do
		result[id] = weight / total * 100
	end
	return result
end

return Loot
```

- Weights need not add up to 100. Odds are weight divided by the sum.
- Luck must be applied before the roll, to the weights. "Roll twice and take the better one" or "add 10 % to legendary" give odds nobody can state.
- The client never rolls and never sends a result. It asks "open crate 3" and receives what it got.

## Pity

Pure chance means some player opens hundreds of crates without the rare item. If the game should bound that, count misses per player and table in the save:

- **Hard pity:** after N rolls without the top rarity the next roll is that rarity.
- **Soft pity:** from roll M on, the top weight rises with each miss.
- Reset the counter when the rarity drops. Show the counter; it turns bad luck into progress.

## Drops in the world

- Decide loot per player ("instanced"): each player who took part in a kill gets an own roll and sees only the own drops. Shared drops start fights and reward the fastest clicker.
- The server stores the pending drop; the client shows a model with a beam in the rarity colour. Picking up sends the drop id, the server checks owner and distance.
- Drops expire after a while. Rare ones go to a mailbox instead of vanishing.
- Guaranteed loot first, random on top: a boss always gives its material, and sometimes the weapon.

## Duplicates

Decide before release what the second copy means: stack, convert into a currency or shards, raise the item's level. A collection game where most rolls give nothing new feels bad from the middle on; conversion keeps every roll worth something.

## Prove the numbers

Run the table 100,000 times in a test script and print counts, the average rolls to the top item and the worst streak. Compare with what you wrote in the interface. Do it again after every change to weights or luck.

## Paid random items

If a random reward is bought with Robux, or with a currency that can be bought with Robux, platform rules apply:

1. Ask `PolicyService:GetPolicyInfoForPlayerAsync(player)` in a `pcall`, on the server. If `ArePaidRandomItemsRestricted` is true, this player must not get the paid random item. Hide it and offer a direct purchase or a free way instead, and refuse it on the server too. If the call fails, treat the player as restricted.
2. Show the numeric chance of every possible outcome before the purchase, adding up to 100 %, and update it when luck boosts apply. Rarity names alone are not enough.
3. Allow trading of paid items only if `IsPaidItemTradingAllowed` is true for both sides.
4. Declare paid random items in the game's maturity questionnaire, and test both cases with the Player Emulator in Studio.

Do not keep country lists yourself; the service knows the rules per player. Rewards for watching a video ad must not be random items at all.

## Reveal

The result is fixed the moment the server answers; the opening animation is a show. Build tension for one to three seconds, scale it with rarity, and offer "skip" and, where it fits, opening several at once for players who have seen it a hundred times.

## Sources

- Roblox Creator Docs: [PolicyService](https://create.roblox.com/docs/reference/engine/classes/PolicyService),
  [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items),
  [Random](https://create.roblox.com/docs/reference/engine/datatypes/Random),
  [Rewarded video ads](https://create.roblox.com/docs/production/promotion/rewarded-video-ads) (rewards must not be randomized)
