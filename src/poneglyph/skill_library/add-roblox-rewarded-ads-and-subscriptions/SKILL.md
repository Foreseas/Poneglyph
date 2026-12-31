---
name: add-roblox-rewarded-ads-and-subscriptions
description: "Earn from a Roblox game beyond passes and products: rewarded video ads with availability check, server-side show call and reward through the receipt handler, good ad placements and the eligibility rules, and subscriptions with status checks, change events, purchase prompts and benefits that feel worth a monthly price. Use for watch-an-ad buttons and monthly memberships."
metadata:
  version: "1.0.0"
  tags: "roblox-rewarded-ads, roblox, rewarded-video, adservice, subscriptions, monthly-membership, ad-monetization"
  requires: "code-reading, code-editing"
  example-task: "Add a 'watch an ad for 2x coins for 10 minutes' button and a monthly VIP subscription to my Roblox game."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio"
---

# Add Roblox rewarded ads and subscriptions

Most players never spend Robux. Rewarded video lets them pay with time, and a subscription gives regular players a reason to pay a little every month. Both build on things you already have: a developer product and a receipt handler.

The person creates the developer product, the ad placement and the subscription in the Creator Hub. Ask for their ids or use the ones already in the project; the ids in the samples are placeholders. What the reward and the benefits are comes from the person and the game's economy.

## Rewarded video ads

The player presses a button, watches a full-screen video of 6 to 30 seconds and gets a reward.

**Before you build:** the game must be public, have a reviewed content questionnaire, about 2,000 unique visitors per month or more, and no free-form user creation, strong language, romance or private hangout spaces. The publisher must be 13 or older with a verified account. Switch on serving under Monetization > Ads > Settings in the Creator Hub.

**The reward is a developer product** made for this game. Watching the ad creates a receipt for it, and your normal `ProcessReceipt` grants it. So a product that players can also buy becomes "buy it or watch for it".

```lua
-- Client: show the button only if an ad is ready
local AdService = game:GetService("AdService")

local function refreshAdButton(button: GuiButton)
	local ok, result = pcall(function()
		return AdService:GetAdAvailabilityNowAsync(Enum.AdFormat.RewardedVideo)
	end)
	button.Visible = ok and result.AdAvailabilityResult == Enum.AdAvailabilityResult.IsAvailable
end
```

```lua
-- Server: show the ad
local AdService = game:GetService("AdService")

local REWARD_PRODUCT_ID = 0 -- placeholder: the id of this game's developer product

showAdRemote.OnServerEvent:Connect(function(player: Player)
	local ok, result = pcall(function()
		local reward = AdService:CreateAdRewardFromDevProductId(REWARD_PRODUCT_ID)
		return AdService:ShowRewardedVideoAdAsync(player, reward)
	end)
	showAdRemote:FireClient(player, ok and result == Enum.ShowAdResult.ShowCompleted)
end)
```

The reward itself is given in `MarketplaceService.ProcessReceipt`, exactly like a purchase of that product. Do not give anything in the remote handler, or the player gets it twice.

- Call `GetAdAvailabilityNowAsync` only when the offer is about to be seen, for example when the shop opens, and again after an ad only if you offer another one.
- Register the button with `AdService:RegisterAdOpportunityAsync(button, placementId)` to see in the analytics how often the offer was seen and taken. Placements are created in the Creator Hub.
- Protect the character while the ad plays: offer ads in safe places, or pause damage.

**Rules for the reward:** it is given right after the video, it is described clearly on the button ("Watch an ad: 2x coins for 10 minutes"), it is not Robux, not a random item, and not something that breaks the economy. Ads must be a choice, never a gate that blocks progress.

**Good placements:** a second daily reward, a revive, a short boost, a free spin of something that is not random in value, a skip of a wait. Put the offer where the player already wants the thing, not in a corner of the menu. Rewards that feed the core loop get watched; decoration does not. Roblox publishes playbooks per genre.

## Subscriptions

A subscription is bought once and renews every month until cancelled, priced in Robux or in local currency. Create it in the Creator Hub under Monetization > Subscriptions; its id looks like `EXP-11111111`. A game can have up to 50.

```lua
-- Server
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")

local SUBSCRIPTION_ID = "EXP-00000000" -- placeholder: the id from the Creator Hub

local function refresh(player: Player)
	local ok, status = pcall(function()
		return MarketplaceService:GetUserSubscriptionStatusAsync(player, SUBSCRIPTION_ID)
	end)
	if ok then
		player:SetAttribute("IsSubscriber", status.IsSubscribed)
	end
end

Players.PlayerAdded:Connect(refresh)
Players.UserSubscriptionStatusChanged:Connect(function(player, subscriptionId)
	if subscriptionId == SUBSCRIPTION_ID then
		refresh(player)
	end
end)
```

- The status check works on the server only. The prompt can come from the client or server: `MarketplaceService:PromptSubscriptionPurchase(player, SUBSCRIPTION_ID)`.
- Check the status on join and on the change event; do not store "is subscriber" in your save. When the subscription ends, the benefits end.
- If the call fails, keep the last known state for this session instead of removing benefits.
- Some players may not buy subscriptions; `PolicyService:GetPolicyInfoForPlayerAsync` returns `IsEligibleToPurchaseSubscription`. Hide the offer for them.
- All subscriptions of a game can be owned at once; there are no tiers that exclude each other. Design them as separate offers or as one.

**What to put in:** benefits that matter every session and add up over a month: a daily currency or item grant, a permanent modest multiplier, extra slots, a cosmetic set that changes monthly, the premium track of the season pass. Never the core game. A good test: would a regular player feel the loss in the first session after cancelling?

**Rules:** say clearly what the subscription contains and that it renews; do not ask for extra tasks before a paying player gets the benefits; do not send players to buy on another platform. Prices in Robux can change only once every 60 days; local-currency prices cannot change at all, so choose them carefully.

**A pass turned into a subscription:** players who own the old pass keep its benefits for ever. Check `UserOwnsGamePassAsync` or the subscription status.

## Fit them into the economy

- Give every ad reward and every subscription grant a value in minutes of play, and add it to your economy sheet as a source.
- Log grants as economy events so that the charts show how much currency comes from ads.
- Use the "exclude likely spenders" setting for ads only when the ad reward can also be bought.
- Try a new placement on a share of the players first with an experiment, and watch retention as well as earnings.

## Sources

- Roblox Creator Docs: [Rewarded video ads](https://create.roblox.com/docs/production/promotion/rewarded-video-ads),
  [Rewarded Video Playbook](https://create.roblox.com/docs/production/promotion/rewarded-video-playbook),
  [AdService](https://create.roblox.com/docs/reference/engine/classes/AdService),
  [Subscriptions](https://create.roblox.com/docs/production/monetization/subscriptions),
  [Subscription design](https://create.roblox.com/docs/production/game-design/subscription-design),
  [PolicyService](https://create.roblox.com/docs/reference/engine/classes/PolicyService)
