---
name: award-roblox-badges
description: "use this when awarding or checking Roblox badges for player achievements — creating a badge in the Creator Dashboard, finding its badge ID, awarding it from a server script with BadgeService:AwardBadgeAsync after checking IsEnabled from GetBadgeInfoAsync, checking ownership with UserHasBadgeAsync or in batches with GetUserBadgesAsync, reading AwardCount and Rarity, and handling pcall errors and rate limits (Badge, Abzeichen, Auszeichnung, Badge vergeben, Erfolg, Achievement)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): production/publishing/badges (5 free badges per 24 hours GMT, 100 Robux each additional, 512x512 template and circular crop, disabled badges cannot be earned, reorder up to 50, Copy Asset ID, server-side AwardBadgeAsync, IsEnabled, UserHasBadgeAsync, GetUserBadgesAsync batches of up to 100 with BadgeId and AwardedDate, AwardCount, PastDayAwardCount, Rarity as share of past-day visitors, cached statistics), reference/engine/classes/BadgeService (AwardBadgeAsync conditions, server only, rate limit 50 + 35 * users per minute, GetUserBadgesAsync server scope and rate limit, deprecated IsDisabled and IsLegal). 2026-12-29: example marked as a ModuleScript. BadgeService reference checked for GetUserBadgesAsync; invalid batch size and request errors now return nil plus an error instead of an empty set."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no badge was created or awarded"
  resources: "references/background.md"
  tags: "roblox, badges, badgeservice, awardbadgeasync, achievements, engagement"
  example-task: "Award a badge from the server when a player finishes the obby for the first time, without errors if the badge is disabled or the web call fails."
---
# Award Roblox badges

## When to use / not
- Use when players should receive a badge for reaching a goal, and the game needs to award it safely and check who already owns it.
- Use when awarding fails, a badge is disabled, or badge ownership must be checked for several badges at once.
- Not for designing quest or progression systems beyond the badge award itself.
- Not for selling items or handling purchases.
- Never award badges from a LocalScript; awarding works only from server scripts.

## Steps
1. **Create the badge:** in the Creator Dashboard, open the game's menu and choose **Create Badge**. Up to 5 badges are free per game in a 24-hour period (GMT); each additional badge in that period costs 100 Robux. Use a 512×512 pixel image; the upload crops it to a circle, so keep important details inside the circle. A disabled badge is not shown on the game's page and cannot be earned.
2. **Find the ID:** in **Engagement** > **Badges**, open the badge menu and choose **Copy Asset ID**. Up to 50 badges can be reordered at once with drag and drop.
3. **Check it can be awarded:** on the server, call `BadgeService:GetBadgeInfoAsync(badgeId)` in `pcall` and read `IsEnabled`. `IsDisabled` is deprecated; use `GetBadgeInfoAsync` and `IsEnabled` instead. `IsLegal` is deprecated and always returns true.
4. **Award from the server:** `BadgeService:AwardBadgeAsync(userId, badgeId)` returns true on success. The player must be connected, must not already have the badge (a player who deleted it can earn it again), the call must come from a server Script or a ModuleScript required by one, the place must belong to the badge's experience, and the badge must be enabled. Wrap the call in `pcall`.
5. **Respect limits:** the AwardBadgeAsync rate limit is `50 + 35 * [number of users]` per minute. Avoid awarding in tight loops.
6. **Check ownership:** `BadgeService:UserHasBadgeAsync(userId, badgeId)` checks one badge. `BadgeService:GetUserBadgesAsync(userId, badgeIds)` checks up to 100 badge IDs and returns owned badges as dictionaries with `BadgeId` and `AwardedDate`; its rate limit is `10 + 5 * [number of players]` per minute in each server.
7. **Show badge details:** `GetBadgeInfoAsync` returns `Name`, `Description`, `IconImageId`, `AwardCount`, `PastDayAwardCount` and `Rarity`. `Rarity` is the share of visitors who earned the badge in the past day, from 0.0 to 1.0, not the share of all players ever. Results are cached for a short time.

## Pitfalls
- Calling AwardBadgeAsync from the client.
- Awarding without `pcall`, so a web error breaks the script.
- Using the deprecated `IsDisabled` or `IsLegal` in new code.
- Reading `Rarity` as the percentage of all players who ever earned the badge.
- Passing more than 100 badge IDs to `GetUserBadgesAsync`.

```luau
--!strict
-- ModuleScript in ServerScriptService: award a badge safely from the server. Call it with require().
local BadgeService = game:GetService("BadgeService")

local function awardBadge(player: Player, badgeId: number): boolean
	local infoOk, badgeInfo = pcall(function()
		return BadgeService:GetBadgeInfoAsync(badgeId)
	end)
	if not infoOk then
		warn("Error while fetching badge info:", badgeInfo)
		return false
	end
	if not badgeInfo.IsEnabled then
		return false
	end

	local hasOk, hasBadge = pcall(function()
		return BadgeService:UserHasBadgeAsync(player.UserId, badgeId)
	end)
	if not hasOk then
		warn("Error while checking badge ownership:", hasBadge)
		return false
	end
	if hasBadge then
		return false
	end

	local awardOk, awarded = pcall(function()
		return BadgeService:AwardBadgeAsync(player.UserId, badgeId)
	end)
	if not awardOk then
		warn("Error while awarding badge:", awarded)
		return false
	end
	return awarded
end

return awardBadge
```

Background, ownership batch example and sources: [references/background.md](references/background.md).
