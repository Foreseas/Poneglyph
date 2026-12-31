---
name: add-roblox-codes-and-group-rewards
description: "Add redeemable codes and community rewards to a Roblox game: code tables with expiry and use limits, one redemption per player stored in the save, rate limits against guessing, changing codes without publishing, rewards for joining the group, for liking or favouriting within the rules, and for playing with friends. Use for promo codes, creator codes, group bonuses and launch campaigns."
metadata:
  version: "1.0.0"
  tags: "roblox-codes, roblox, promo-codes, redeem-code, group-reward, community-rewards, launch-campaign"
  requires: "code-reading, code-editing"
  example-task: "Add a code box to my Roblox game where players redeem codes like RELEASE for 500 coins, once per player."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general live-game practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Add Roblox codes and group rewards

Codes are a cheap reason to follow the game outside Roblox, and a group bonus is a cheap reason to join the community. Both give currency out of nothing, so treat them as part of the economy.

## Code table

```lua
-- ServerStorage.Codes (or better: values from a config, see below)
-- placeholder codes and rewards: real codes, currencies and amounts come from the person
return {
	EXAMPLE1 = { reward = { Coins = 500 }, expires = 1767225600 }, -- example unix time, UTC
	["2EXAMPLE"] = { reward = { Gems = 25 } },
	EXAMPLE3 = { reward = { Boost2x = 900 }, maxUses = 50000 },
}
```

- Keys are upper case; compare the input after trimming and `string.upper`.
- `expires` in server time (`os.time()`), never the client's clock. `expires` and `maxUses` are optional.
- Rewards are data the reward function understands. No code strings that run.

## Redeem on the server

```lua
local Codes = require(game:GetService("ServerStorage").Codes)

local COOLDOWN = 2 -- seconds between tries, an example value
local lastTry: { [Player]: number } = {}

redeemFunction.OnServerInvoke = function(player: Player, input: unknown): string
	if typeof(input) ~= "string" or #input > 32 then
		return "Invalid"
	end
	local now = os.clock()
	if now - (lastTry[player] or 0) < COOLDOWN then
		return "TooFast"
	end
	lastTry[player] = now

	local code = string.upper((string.gsub(input, "%s+", "")))
	local entry = Codes[code]
	if not entry then
		return "Invalid"
	end
	if entry.expires and os.time() > entry.expires then
		return "Expired"
	end
	local profile = getProfile(player) -- your loaded player data
	if not profile then
		return "NotReady"
	end
	if profile.redeemedCodes[code] then
		return "AlreadyUsed"
	end
	profile.redeemedCodes[code] = os.time() -- mark first, then give
	giveReward(player, entry.reward)
	return "Success"
end
```

- "Used" is stored in the player's save, in the same write as the reward. A separate store for used codes can disagree with the save after a failed write.
- The cooldown per player stops guessing. Answer "Invalid" the same way for wrong and for unknown codes.
- A global limit (`maxUses`) needs a counter all servers share: `IncrementAsync` on a data store key per code, checked before giving. It is only roughly exact under load, so use it for "first 50,000", not for "first 10".
- Never ship the table to the client. A code list in `ReplicatedStorage` is public within a day.

## Change codes without publishing

Hard-coded tables need a new version and new servers for every code. Better: keep the codes in an experience config (ConfigService) or in a data store entry that servers read every few minutes. Then a code announced in a video works at once, and a leaked one can be switched off.

## The box

- One text box, one button, one line for the result. Show clear answers: redeemed, already used, expired, not found.
- Say where codes come from: "Follow our group for new codes."
- Show the reward with the same celebration as any other reward.
- Do not open the code window by itself at every join.

## Group rewards

```lua
-- Server
local GROUP_ID = 0 -- placeholder: the id of this game's own group

local function isMember(player: Player): boolean
	local ok, result = pcall(function()
		return player:IsInGroupAsync(GROUP_ID)
	end)
	return ok and result
end
```

- Give a lasting, modest bonus (for example 10 % more coins, a daily chest or a chat tag), not a one-time pile. A one-time reward makes players join and leave.
- The result is cached per session; a player who joins the group while playing needs to rejoin the game, or you offer a "check again" button with a cooldown.
- Rank-based perks: `player:GetRankInGroupAsync(GROUP_ID)`. Staff tools need a server-side check of the rank on every use.
- `GroupService:PromptJoinAsync(GROUP_ID)` on the client lets a player join without leaving the game.

## Likes, favourites and friends

- A game cannot read whether one player liked or favourited it, so do not promise a personal reward for it. Use shared goals instead: "At 10,000 likes everybody gets a code." You publish the code yourself when the number is reached.
- Friends: reward playing together. `player:GetFriendsInServerAsync()` tells whether friends are here; give a small bonus while they are. For invites use the invite prompt of `SocialService` and reward the inviter when the invited player joins through it and plays a while, with a cap per day.
- Rewards must not ask for anything outside Roblox's rules: no personal data, no off-platform accounts as a condition.

## Economy check

Sum what all active codes give to a new player and compare it with an hour of normal play. Codes worth more than a few hours make the first session meaningless; codes worth a few minutes are not worth typing. Time-limited boosts are safer than currency.

## Sources

- Roblox Creator Docs: [Player](https://create.roblox.com/docs/reference/engine/classes/Player) (IsInGroupAsync, GetRankInGroupAsync, GetFriendsInServerAsync),
  [GroupService](https://create.roblox.com/docs/reference/engine/classes/GroupService),
  [Experience configs](https://create.roblox.com/docs/production/configs),
  [Player invite prompts](https://create.roblox.com/docs/production/promotion/invite-prompts)
