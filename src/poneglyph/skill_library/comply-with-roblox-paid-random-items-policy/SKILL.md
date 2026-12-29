---
name: comply-with-roblox-paid-random-items-policy
description: "use this when a Roblox game sells random virtual items directly or indirectly with Robux, such as prize wheels, eggs, loot chests, luck boosts, pity systems or paid shop refreshes, and the odds disclosure, rounding, pity and outcome rules must be met, or when PolicyService:GetPolicyInfoForPlayerAsync reports ArePaidRandomItemsRestricted or IsPaidItemTradingAllowed for a player (Paid Random Items, bezahlte Zufallsgegenstände, Lootbox, Gewinnchance, Odds, Wahrscheinlichkeit anzeigen, PolicyService, Glücksrad)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): production/monetization/paid-random-items (direct and indirect Robux purchases, item types, all outcomes and actual numerical odds, Info/Details pop-up with descriptive word, percentages summing to exactly 100%, rounding to four or more decimal places lower than the first non-zero decimal with disclaimer, same odds per list, updated remaining odds, odds modifiers explained and updated, unpaid action rewards exempt, restricted-user treatments, trading restriction, FAQ on video ads, changing odds, deterministic purchase sequences, paid shop refresh, pity, zero-benefit skins), reference/engine/classes/PolicyService (GetPolicyInfoForPlayerAsync dictionary fields, pcall, error messages, client only for local player). 2026-12-29: PolicyService reference checked. Paid random items are allowed only when ArePaidRandomItemsRestricted is explicitly false; a missing field denies access."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no legal review"
  resources: "references/background.md"
  tags: "roblox, paid-random-items, compliance, policyservice, odds-disclosure, lootbox"
  example-task: "Check whether a gem egg bought with Robux shows correct odds and is hidden for players whose policy restricts paid random items."
---
# Comply with the Roblox paid random items policy

## When to use / not
- Use when a game offers random virtual items that players buy with Robux, or with in-game currency that can be bought with Robux, and you need to disclose odds and handle restricted players.
- Use when adding luck boosts, pity systems, paid shop refreshes or trading of paid items.
- Not for designing drop rates or economy balance beyond the disclosure and policy requirements.
- Not for randomized rewards earned only by actions without Robux or purchasable currency; those do not require odds disclosure.
- Never show a paid random item generator to a player whose `ArePaidRandomItemsRestricted` is true without one of the allowed treatments.
- Never let a player with `IsPaidItemTradingAllowed` false trade outcomes of paid random items or other paid items.
- Never reward randomized items for watching video ads.

## Steps
1. **Identify paid random items:** capsule types (prize wheel, egg, chest), enhancement types (random-duration potion, upgrade with a chance), combination types, and probability modifiers (luck boosts, pity systems, rate-up scrolls). Indirect purchases count, for example keys, re-roll tokens or spin tickets bought with Robux. A sequence of paid purchases that ends in a free random item counts, and so does a paid shop refresh.
2. **Disclose outcomes and odds before purchase:** show all possible outcomes and their actual numerical odds as percentages that sum to exactly 100%. If there are too many outcomes, put the itemized list in a clickable pop-up with an "Info" or "Details" icon visible before purchase; a standalone (i) symbol without a descriptive word is not sufficient.
3. **Round carefully:** for long decimals, round to four or more decimal places lower than the decimal place with the first non-zero number, and add a disclaimer such as "Probabilities are rounded; total of displayed individual probabilities may not equal 100%." If many items share the same odds, "Odds for each item listed below: X%" at the start of the list is acceptable.
4. **Keep odds current:** if a player can obtain an outcome only once, update the remaining odds. If odds change over time, disclose all rates and conditions at purchase. For pity systems, show updated odds before each purchase if each purchase changes them; if odds stay fixed until a threshold, disclose the number of purchases needed.
5. **Explain paid odds modifiers:** paid items that change odds, such as a lucky potion, must be explained numerically before purchase, and displayed odds must update while they are active.
6. **Avoid zero-benefit outcomes:** every purchase must give a non-zero benefit. A skin for a weapon the player does not own is not allowed as a paid random outcome.
7. **Check policy per player:** call `PolicyService:GetPolicyInfoForPlayerAsync(player)` in `pcall`. On the client it works only for the local player. If the call fails, treat the player as restricted rather than showing the generator.
8. **Apply a treatment for restricted players:** an unpaid earnable path; outcomes in a disclosed pre-determined order; direct guaranteed purchase priced on expected value; removing or hiding the paid random item; blocking purchase with an error message; or moving the player away from those parts of the game.
9. **Enforce on the server:** decide purchases and rewards on the server and check the policy there again, because UI visibility on the client can be changed by the client.

## Pitfalls
- Disclosing odds only after purchase, or only for direct Robux purchases.
- Odds that do not add up to 100% without the rounding disclaimer.
- Showing the same static odds while a luck boost or pity counter has changed them.
- Treating a failed policy lookup as "not restricted".
- Letting the client decide whether a restricted player may buy.

```luau
--!strict
-- ModuleScript in ServerScriptService: decide on the server whether a player may use paid random items. Call paidRandomItemsAllowed again before each purchase, grant or trade.
local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")

local function paidRandomItemsAllowed(player: Player): (boolean, boolean)
	local ok, info = pcall(function()
		return PolicyService:GetPolicyInfoForPlayerAsync(player)
	end)
	if not ok or type(info) ~= "table" then
		-- Fail closed: hide paid random items and paid-item trading.
		return false, false
	end
	local policy = info :: { [string]: any }
	-- Missing fields deny access: only an explicit false allows paid random items.
	return policy.ArePaidRandomItemsRestricted == false, policy.IsPaidItemTradingAllowed == true
end

Players.PlayerAdded:Connect(function(player: Player)
	local canUseRandom, canTradePaid = paidRandomItemsAllowed(player)
	player:SetAttribute("PaidRandomItemsAllowed", canUseRandom)
	player:SetAttribute("PaidItemTradingAllowed", canTradePaid)
end)

return paidRandomItemsAllowed
```

Background and sources: [references/background.md](references/background.md).
