---
name: add-roblox-social-play
description: "Make a Roblox game better with friends: co-op moments, invites at the right time, spawning near friends, referral rewards that cannot be abused, parties, emotes and quick messages within the chat rules. Use when players play alone, sessions are short, or few players come through friends."
metadata:
  version: "1.0.0"
  tags: "roblox-social, roblox, friends, invites, parties, co-op, referral"
  requires: "code-reading, code-editing"
  example-task: "Make people bring their friends into my Roblox game."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Add Roblox social play

Days on which friends play together are one of the signals for Home recommendations, and other players are content you do not have to build. An invite button cannot create that; the game needs a
reason first.

## 1. Build the reason

Choose one or two that fit the core loop:

- **Shared goal:** a boss, a delivery or a rescue that is easier for two, never impossible alone.
- **Different roles:** one drives, one watches the door. Fill empty roles with computer players, so that small groups can start.
- **Visible achievements:** a base, a pet or a title that others walk past.
- **Exchange:** trading, gifts, visiting someone's plot.
- **Small bonus for being together:** for example 10 % more coins per friend on the server, up to 30 %. Nobody may feel punished for playing alone.
- **Funny failures:** ragdolls, chain reactions, things friends do to each other.

Avatars matter: players dress them to be seen. Do not hide or replace them without a good reason.

## 2. Bring friends to the same place

- Check friends with `player:IsFriendsWithAsync(otherUserId)` on the server, once per pair and in `pcall`, then keep the result.
- Spawn friends near each other or offer a "go to friend" button. Give them the same team where that is fair.
- Keep some free slots per server, so that friends can still join, and keep private servers cheap.
- When a group changes place, teleport all of them in one call.

## 3. Invite at a good moment

Ask after a success (round won, boss defeated, new area), not at the start and not during action. Once per session is enough.

```lua
local Players = game:GetService("Players")
local SocialService = game:GetService("SocialService")

local player = Players.LocalPlayer

local function inviteFriends(message: string)
	local ok, canInvite = pcall(function()
		return SocialService:CanSendGameInviteAsync(player)
	end)
	if not (ok and canInvite) then
		return -- also hide the button in this case
	end
	local options = Instance.new("ExperienceInviteOptions")
	options.PromptMessage = message
	options.LaunchData = "invite:boss" -- at most 200 characters; no secrets, the player can see it
	SocialService:PromptGameInvite(player, options)
end
```

The server reads `player:GetJoinData()` when the friend arrives. Treat `LaunchData` as untrusted input: allow known values only, never amounts or item names to be granted.

## 4. Referral rewards

`player:GetJoinData().ReferredByPlayerId` names the inviting player. Pay the reward on the server and close the usual loopholes:

- The invited player has never played before (check the saved profile), and each account counts once, forever.
- Pay when the friend has done something, for example finished the first round. Joining alone invites throwaway accounts.
- Reward both, with cosmetics or small gifts, and set a limit per day.
- The inviter may be on another server or offline: store the reward and hand it over at their next join.

## 5. Communication within the rules

- Chat runs through `TextChatService`. Many younger players have no chat, so the game has to be playable without it: pings, emotes, markers in the world.
- Preset messages have to be short calls about the current situation ("Need help", "Defending this area"). Anything that can be combined into a free conversation is not allowed.
- Every text a player writes for others (pet names, signs) must be filtered.

## Done when

Two friends can find each other within 30 seconds, there is a moment both talk about, someone alone still has fun, and the share of days with friends rises in the analytics.

## Sources

- Roblox Creator Docs: [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox),
  [Invite prompts](https://create.roblox.com/docs/production/promotion/invite-prompts),
  [Referral system](https://create.roblox.com/docs/production/promotion/referral-system),
  [Preset systems](https://create.roblox.com/docs/chat/preset-system-guidelines), [Discovery](https://create.roblox.com/docs/discovery)
- Four co-op roles with computer players in empty seats: [last-bus-home](https://github.com/MaxQiisagayassrigger/last-bus-home) (MIT)
