---
name: build-roblox-inventory-and-trading
description: "Build a Roblox inventory, hotbar, item definitions, crafting and player-to-player trading or gifting without duplication: unique items and stacks, server-only changes, two-step confirmation, one swap without yields, saving both sides and scam protection. Use for items, backpacks, trade windows and dupe bugs."
metadata:
  version: "1.0.0"
  tags: "roblox-inventory, roblox, trading, items, hotbar, crafting, duplication"
  requires: "code-reading, code-editing"
  example-task: "Add an inventory and safe player trading to my Roblox game without item duplication."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox inventory and trading

Duplicated items ruin an economy for good. They nearly always arise in one of three ways: something yields between checking and changing, two servers have the same profile open, or only one side of a trade is saved.

## Two tables

**Definitions** (shared, never saved): `Items.Sword = { name, icon, rarity, maxStack = 1, tradable = true }`.

**Possession** (profile, server only):

```lua
profile.stacks = { Wood = 34, Stone = 12 } -- equal things: only a number
profile.uniques = { ["8f1c…"] = { kind = "Sword", level = 3 } } -- things with own properties: id from GenerateGUID
```

Save ids of definitions, never names or models. Never delete unknown ids when loading, because they may come from a newer version. A tool in the backpack is only the picture of an entry, not the entry itself.

## All changes through a few functions

`canAdd`, `add`, `remove`, `has`, `move`. They run on the server, do not yield, return success, and never let a number become negative. Check the space **before** a price is paid. Clients send wishes ("equip slot 3"), and the server checks type, whole number, range, ownership.
NaN and fractions like 0.5 are popular attempts:

```lua
local function isCount(n: any, max: number): boolean
	return type(n) == "number" and n == n and n % 1 == 0 and n >= 1 and n <= max
end
```

Send the client the complete inventory once and then only changes.

## Trading

1. **Ask and accept.** The request ends after 30 seconds. Both must be free, near each other or in the same menu, and allowed to trade.
2. **Offer.** The trade stores only *intentions* (ids and numbers). The things stay in their owner's inventory. A cancelled trade then needs no return and cannot lose anything.
3. **Every change removes both confirmations** and blocks the button for some seconds. That prevents the classic last-second swap.
4. **Confirm twice:** "ready", then a summary with rarity and value, a countdown of about five seconds.
5. **Swap** in one function without a yield:

```lua
local function commit(a, b): (boolean, string?)
	-- 1. check everything again, change nothing
	if not (holdsAll(a.profile, a.offer) and holdsAll(b.profile, b.offer)) then
		return false, "An item is no longer there."
	end
	if not (fitsAfterSwap(a, b) and fitsAfterSwap(b, a)) then
		return false, "Not enough space."
	end
	-- 2. take from both, then give to both; no task.wait, no DataStore, no remote call that waits
	local fromA, fromB = takeAll(a.profile, a.offer), takeAll(b.profile, b.offer)
	giveAll(b.profile, fromA)
	giveAll(a.profile, fromB)
	return true, nil
end
```

6. **Save both at once.** If the server crashes between the two saves, one item exists twice or not at all. Reduce the risk: save immediately, write a trade number into both profiles and a log, and keep both locked until the saves are confirmed.

Block during a trade: selling, dropping, equipping, starting a second trade. End the trade when somebody leaves, dies or changes the place.

## Dropping, free kits and crashes

- **Dropped items:** others may pick them up only after the loss of the first owner has been saved. Loss first, then gain.
- **Free items** carry a permanent mark of origin, cannot be sold, and stack only with the same mark. Otherwise a free starter kit becomes money.
- **Refund after a server crash:** check the reason in `BindToClose`. A server that closes because the last player left is not a crash, or leaving becomes a way to save lost equipment.
- **Things used up at the start of an action** (key, ticket): reserve them and charge at the end. That is simpler than giving them back.

## Protection for players

- Mark rare things, show changes in colour, and warn when one side offers nothing.
- Things bought with Robux: check with `PolicyService` (`IsPaidItemTradingAllowed`), and look at the current rules for trading paid items.
- A waiting time or a minimum level for new accounts makes stolen accounts and bots less attractive.
- Log each trade (time, both ids, content). Without this you cannot help anyone.

## Looking for a duplication bug

Search for every place that changes possession and check: is there a wait between checking and changing? Can it run twice at the same time? What happens when the player leaves at this moment? Does another server load before this one has saved? Then
reproduce it with two clients and a slow connection before repairing anything.

## Sources

- Intentions instead of a deposit, checking again, conserving the number: [SurvivorCore](https://github.com/TemujinCalidius/SurvivorCore) (MIT). Both confirmations removed by each
  change: [GrowABrainrot](https://github.com/Holmes-99/GrowABrainrot) (MIT)
- Dropping, free kits and refunds: real cases in `lessons-from-a-roblox-co-op-shooter`
- Session locks for profiles: [ProfileStore](https://github.com/MadStudioRoblox/ProfileStore) (Apache-2.0)
- Roblox Creator Docs: [PolicyService](https://create.roblox.com/docs/reference/engine/classes/PolicyService),
  [Data store best practices](https://create.roblox.com/docs/cloud-services/data-stores/best-practices)
