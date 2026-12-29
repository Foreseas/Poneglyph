# Filter player text in Roblox: background

## Notes
Optional `textContext` of `FilterStringAsync`. The `TextFilterContext` enum page says `PublicChat` applies the strictest filtering; the `FilterStringAsync` reference gives `PrivateChat` as default and says the parameter does not impact the result. Pass the matching context anyway and treat the NonChat result method as the protection.

If a game does not apply text filtering, Roblox removes the game until filtering is added.

While a temporary text limit is active, features that collect player text, filter it and show it to others are limited to one submission per player every 60 seconds; faster submissions show a timer icon instead.

Quick Words are preset approved phrases; by May 2027 preset phrases players can use, especially in chat, must go through Quick Words per the chat guidelines.

## Server example (not run in Roblox Studio)
```lua
--!strict
-- Script in ServerScriptService; RemoteEvent "SetSignText" in ReplicatedStorage
local TextService = game:GetService("TextService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local setSignText = ReplicatedStorage:WaitForChild("SetSignText") :: RemoteEvent
local Players = game:GetService("Players")
local MIN_INTERVAL = 60 -- seconds, meets the one-minute rule
local MAX_LENGTH = 80 -- bytes, example value
local MAX_NAME = 32 -- bytes, example value
-- keyed by UserId so a quick rejoin keeps the limit; share this table (e.g. via a module)
-- with every other remote that accepts public editable text
local lastSubmit: {[number]: number} = {}
local revision: {[Instance]: number} = {}

local function okString(s: unknown, max: number): boolean
	return typeof(s) == "string" and #s > 0 and #s <= max and utf8.len(s) ~= nil
end

local function filterForBroadcast(text: string, fromUserId: number): string?
	local ok, result = pcall(TextService.FilterStringAsync, TextService, text, fromUserId, Enum.TextFilterContext.PublicChat)
	if not ok then
		return nil
	end
	local ok2, filtered = pcall((result :: TextFilterResult).GetNonChatStringForBroadcastAsync, result)
	if not ok2 then
		return nil
	end
	return filtered
end

-- signs live in workspace.Signs; each sign model has an OwnerUserId attribute set by the server
local signs = workspace:WaitForChild("Signs")

local function ownedSign(player: Player, name: string): (Instance?, TextLabel?)
	local sign = signs:FindFirstChild(name)
	if not sign or sign:GetAttribute("OwnerUserId") ~= player.UserId then
		return nil, nil -- ownership is decided on the server
	end
	return sign, sign:FindFirstChildWhichIsA("TextLabel", true) :: TextLabel?
end

setSignText.OnServerEvent:Connect(function(player: Player, text: unknown, signName: unknown)
	local now = os.clock()
	local uid = player.UserId
	if now - (lastSubmit[uid] or -math.huge) < MIN_INTERVAL then
		return
	end
	if not okString(text, MAX_LENGTH) or not okString(signName, MAX_NAME) then
		return
	end
	local sign, label = ownedSign(player, signName :: string)
	if not sign or not label then
		return
	end
	lastSubmit[uid] = now
	local rev = (revision[sign] or 0) + 1
	revision[sign] = rev
	local ownerAtStart = sign:GetAttribute("OwnerEpoch")
	local filtered = filterForBroadcast(text :: string, uid)
	-- the calls above yielded: verify everything again
	local sign2, label2 = ownedSign(player, signName :: string)
	if filtered and player.Parent == Players and sign2 == sign and label2 == label
		and signs:IsDescendantOf(workspace) and revision[sign] == rev
		and sign:GetAttribute("OwnerEpoch") == ownerAtStart then
		label.Text = filtered
	end
end)
```

Any other server code that changes a sign's text or owner should increment the server-set `OwnerEpoch` attribute, so a pending filtered result is dropped even if ownership changed away and back.

## Result format
Per text surface: classification (chat vs editable public text vs per-user text), filter method, who sees the result, rate limit, failure behaviour, storage handling.

## Failure cases
- FilterStringAsync throws because the author left the server: do not show the text.
- Text shows unfiltered for a moment: client displayed its own input before the server answered.
- Sign shows empty text: deprecated GetChatForUserAsync used.
- Game gets temporary text limits: players converse through signs or names; move conversation to TextChatService and keep the rate limit.

## Sources
- Roblox Creator Docs, Text filtering: https://create.roblox.com/docs/ui/text-filtering
- Roblox Engine API, TextService: https://create.roblox.com/docs/reference/engine/classes/TextService
- Roblox Engine API, TextFilterResult: https://create.roblox.com/docs/reference/engine/classes/TextFilterResult
- Roblox Engine API, TextChatService: https://create.roblox.com/docs/reference/engine/classes/TextChatService
- Roblox Creator Docs, Chat system guidelines: https://create.roblox.com/docs/chat/guidelines
- Roblox Creator Docs, Temporary text limits: https://create.roblox.com/docs/ui/temporary-limits
- Roblox Engine API, TextFilterContext: https://create.roblox.com/docs/reference/engine/enums/TextFilterContext
