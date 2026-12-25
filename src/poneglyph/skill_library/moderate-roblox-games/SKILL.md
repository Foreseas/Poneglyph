---
name: moderate-roblox-games
description: "Keep a Roblox game safe and within the rules: filter player text, chat and preset messages, fair bans with the ban API, admin commands, logs, reports, young players and paid items. Use for text input, pet names, signs, moderation tools, cheaters and rule questions."
metadata:
  version: "1.0.0"
  tags: "roblox-moderation, roblox, text-filter, bans, chat-rules, admin-commands, child-safety"
  requires: "code-reading, code-editing"
  example-task: "Let players name their pets in my Roblox game and give me safe admin commands and bans."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Moderate Roblox games

Many players are children. Unfiltered text or a way round the chat rules can cost the whole game, not only one player.

## All text from players goes through the filter

This includes pet names, signs, clan names, notes, search terms others see, text from random letters and text from outside servers.

```lua
-- Server
local TextService = game:GetService("TextService")

local function filterForAll(text: string, authorId: number): string?
	if #text == 0 or #text > 40 then
		return nil
	end
	local ok, result = pcall(function()
		return TextService:FilterStringAsync(text, authorId):GetNonChatStringForBroadcastAsync()
	end)
	return if ok then result else nil -- on failure show nothing, never the original
end
```

- Filter on the server **after** sending, not at each letter. The author's id counts, not the reader's.
- Also filter stored text **again before showing it**, because rules change.
- For a single reader use `GetNonChatStringForUserAsync(userId)`.
- If only `####` remains, ask for another name. Do not say which word was the reason.
- Limit length and pace. Safest of all are names chosen from lists.

## Chat

- Use only `TextChatService`. A chat of your own through text boxes, signs or remote events is not allowed; Roblox can restrict text functions for it.
- Whether someone may chat: `TextChatService:CanUserChatAsync(userId)`. Many cannot, so the game must work without it.
- Preset messages have to be short calls about the game ("Need help", "Ready"). Nothing about place of living, age, contact or relationships, nothing that can be combined into conversations.

## Bans

```lua
local Players = game:GetService("Players")

local function ban(userId: number, days: number, publicReason: string, privateReason: string): boolean
	local ok, err = pcall(function()
		Players:BanAsync({
			UserIds = { userId },
			ApplyToUniverse = true,
			Duration = if days > 0 then days * 86400 else -1, -- -1: permanent
			DisplayReason = publicReason, -- shown to the player, at most 400 characters
			PrivateReason = privateReason, -- only for you
			ExcludeAltAccounts = false,
		})
	end)
	if not ok then
		warn("Ban failed", err)
	end
	return ok
end
```

Fair means: rules can be read in or beside the game, the reason names the rule, there is a way to object, similar cases get similar lengths. Automatic detection alone is not proof. Go in steps: log, cancel the effect, limit functions, kick, ban for a time, ban for good. Delay visible
consequences a little, so that cheaters do not learn what gave them away.

`Player:Kick()` is not a ban, since the player can return at once. A ban list of your own in a data store is no longer needed.

## Admin commands

- Check rights on the **server** at every command, by user id or group rank. A hidden button is not protection.
- Grades: helper (warn, mute), moderator (kick, short ban), owner (everything).
- Check targets and numbers as with every remote call. No command that runs any code.
- Log who did what to whom and why. Admins too are accounts that can be stolen; dangerous commands need a second confirmation, and giving out currency needs a limit.
- **Beware of free admin models.** Many contain back doors. Look for `require(` with a number, `getfenv`, `loadstring`, `HttpService` and unreadable code before you insert anything.

## Before release

- Content rating truthful: blood, fear, gambling-like things, free chat rooms.
- Random items with Robux: exact odds visible, and an alternative where they are restricted (`PolicyService`).
- No links or handles to outside platforms in texts for players without checking current rules and `PolicyService`.
- Players can block and report. Show where.
- Do not collect names, addresses or other personal data, and delete stored data on request.

## Sources

- Roblox Creator Docs: [Text filtering](https://create.roblox.com/docs/ui/text-filtering),
  [Users and bans](https://create.roblox.com/docs/players), [Preset systems](https://create.roblox.com/docs/chat/preset-system-guidelines),
  [Server-side detection](https://create.roblox.com/docs/scripting/security/server-side-detection),
  [Content ratings](https://create.roblox.com/docs/production/promotion/content-ratings)
