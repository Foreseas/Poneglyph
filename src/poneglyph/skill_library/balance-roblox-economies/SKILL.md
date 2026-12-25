---
name: balance-roblox-economies
description: "Balance currency, prices, upgrades, rebirths, drop chances and offline earnings in a Roblox game: plan time to next purchase instead of guessing prices, compute expected value, match sources with sinks and find inflation in economy events. Use for simulators, tycoons and any game with coins, gems, eggs or upgrade costs. Not for Robux receipts."
metadata:
  version: "1.0.0"
  tags: "roblox-economy, roblox, game-balance, currency, progression, rebirth, prices"
  requires: "code-reading, code-editing"
  example-task: "Players in my Roblox simulator have billions of coins after two days. Rebalance prices, income and rebirths."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Balance Roblox economies

Players do not feel prices, they feel **time until the next purchase**. Plan that time and calculate prices from it.

## 1. Plan the time curve first

Starting points to adjust with real data:

| Purchase | Time to earn it |
| --- | --- |
| 1st | under 30 seconds |
| 2nd to 5th | 30 seconds to 2 minutes each |
| rest of the first session | 3 to 5 minutes each |
| later game | one good purchase per session, a big goal every few sessions |

`price = income per second at that point × planned seconds`

Income must come from play as it really is, with walking, menus and mistakes. Measure it with testers; it is often half of the theoretical value.

## 2. Choose growth on purpose

- **Cost:** `cost = base × growth ^ level`. A growth of 1.07 to 1.15 per level suits upgrades bought often, 2 to 5 suits rare tiers.
- **Income** has to grow more slowly than cost, otherwise waiting times shrink to zero. If both grow exponentially, look at the quotient
  `cost / income` over all levels in a table. It should rise slowly and without jumps.
- **Multipliers multiply.** Gear ×3, zone ×2, rebirth ×2, pass ×2 and event ×2 are ×48 together. Write down the largest possible product
  and play the game with it. Prefer adding bonuses of the same kind before multiplying different kinds.
- **Rebirth / prestige:** the second run should be clearly faster than the first and open something new. If it only adds ×2, players
  feel punished.
- **Offline earnings:** cap them, for example at a quarter of normal income for at most two hours, and calculate with the server's time.

Put all numbers in one config module and all formulas in one shared module without side effects. The server uses it to decide, the client
only to show. Then a script can simulate a whole playthrough.

```lua
local Formulas = {}

function Formulas.cost(base: number, growth: number, level: number): number
	return math.floor(base * growth ^ level)
end

-- Seconds until each upgrade is affordable; run it over all levels before players do.
function Formulas.waitTimes(levels: number, base: number, growth: number, income: (number) -> number): { number }
	local result = {}
	for level = 0, levels - 1 do
		result[level + 1] = Formulas.cost(base, growth, level) / income(level)
	end
	return result
end

return Formulas
```

## 3. Random rewards: calculate the expected value

`EV = sum of (chance × value)`. Example: 70 % × 10 + 20 % × 20 + 10 % × 30 = 14 coins per cast. An event fish with 0.1 % × 1,000 adds only 1
coin per cast, but players will also fish much more, and that is what floods the economy. Estimate both: value per try **and** number of tries.

- Chances must add up to 100 %. Test that in code.
- A 1 % drop takes more than 100 tries for about 37 % of players and more than 300 for about 5 %. Add a guaranteed drop after a fixed
  number of tries, or the unlucky ones leave.
- If anything in the chain can be bought with Robux, the exact odds must be shown before the purchase, and for players for whom
  `ArePaidRandomItemsRestricted` is true the offer has to change.

## 4. Every source needs a sink

List all sources (play, quests, daily reward, codes, offline, Robux) and all sinks (upgrades, rerolls, cosmetics, fees, repair). For each source ask
what a rich player spends it on. Good sinks are wanted, not forced: cosmetics, fusing, a tax on trades, limited shop items.

For events use a **separate event currency** that only buys things in the event shop. The main economy then stays untouched.

## 5. Watch it live

Log every gain and spend on the server with `AnalyticsService:LogEconomyEvent`, always with the balance afterwards. Look at:

- **Median balance over time:** rising everywhere means missing sinks. Averages mislead, a few rich players dominate them.
- **Level distribution:** a crowd at one level marks a wall; empty levels are passed too quickly.
- **Top source:** one source with most of the income is either the real core loop or an exploit.

Change prices through Roblox configs so that no new version is needed, one change at a time. Raising prices for things players are saving for
makes them angry. Add a new sink or a new tier instead.

## Done when

A table shows the waiting time for every purchase without jumps, the largest multiplier has been played, chances add up to 100 %, and each source has a sink.

## Sources

- Roblox Creator Docs: [Balance virtual economies](https://create.roblox.com/docs/production/game-design/balance-virtual-economies),
  [Economy events](https://create.roblox.com/docs/production/analytics/economy-events),
  [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items),
  [Configs](https://create.roblox.com/docs/production/configs)
- Curves and caps used by 16 successful games, for comparison: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
- Formulas in one shared module: [power-punch-simulator](https://github.com/LILRINO71/power-punch-simulator) (MIT). Capped offline earnings:
  [GrowABrainrot](https://github.com/Holmes-99/GrowABrainrot) (MIT)
