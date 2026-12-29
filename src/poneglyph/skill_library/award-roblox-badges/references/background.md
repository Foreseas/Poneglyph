# Award Roblox badges — Background

## About badges
A badge is an award given to players who meet a goal, such as completing a difficult objective or playing for a certain time. Received badges appear in the **Badges** category of the player's inventory.

## Creating and managing
- Up to 5 badges free per game in a 24-hour period (GMT); each additional badge costs 100 Robux.
- Icon template 512×512 pixels; the image is trimmed and cropped into a circle.
- **Badge is Enabled** controls whether the badge is shown on the game page and can be earned.
- New badges are added at the end of the list; up to 50 can be reordered at once.
- Badge ID: **Copy Asset ID** in the badge menu under **Engagement** > **Badges**.

## AwardBadgeAsync conditions
- The player must be presently connected.
- The player must not already have the badge; a player may delete an awarded badge and be awarded it again.
- Server script (Script with RunContext Server or Legacy) or a ModuleScript required by one; not a client script.
- The place must be part of the experience associated with the badge.
- The badge must be enabled.
- Rate limit `50 + 35 * [number of users]` per minute. Returns true if awarded successfully.

## Ownership checks
- `UserHasBadgeAsync(userId, badgeId)`: single badge.
- `GetUserBadgesAsync(userId, badgeIds)`: up to 100 IDs; returns dictionaries with `BadgeId` and `AwardedDate`, empty if none owned, order not guaranteed. From a server script, for users not recently in the server only badges of the requesting experience are checked; others are omitted as if not owned. From a client script only the local user can be checked. Rate limit `10 + 5 * [number of players]` per minute in each server.

## Badge info
`GetBadgeInfoAsync` returns Name, Description, IconImageId, IsEnabled, AwardCount, PastDayAwardCount and Rarity (0.0 to 1.0, share of past-day visitors). Statistics are cached for a short time. The Badge Service observability dashboard shows requests by method, status, source and place.

## Batch ownership example (`--!strict`)
```luau
--!strict
-- ModuleScript: list which of the given badges a player owns.
local BadgeService = game:GetService("BadgeService")

-- Returns the owned set, or nil plus an error message. An empty set means a successful lookup with no owned badge.
local function ownedBadges(player: Player, badgeIds: { number }): ({ [number]: boolean }?, string?)
	local owned: { [number]: boolean } = {}
	if #badgeIds == 0 or #badgeIds > 100 then
		return nil, "badgeIds must contain 1 to 100 ids"
	end
	local ok, result = pcall(function()
		return BadgeService:GetUserBadgesAsync(player.UserId, badgeIds)
	end)
	if not ok then
		warn("Error while checking badges:", result)
		return nil, tostring(result)
	end
	for _, entry in result do
		owned[entry.BadgeId] = true
	end
	return owned, nil
end

return ownedBadges
```

## Sources
- https://create.roblox.com/docs/production/publishing/badges
- https://create.roblox.com/docs/reference/engine/classes/BadgeService
