# Customize Roblox characters and avatars — Background

## Options
Most games let players use their own avatar; some add customization systems or limited changes such as helmets or wings. Appearance can be set globally through **Avatar Settings** or modified manually per character through `HumanoidDescription`.

| Property group | Examples |
| --- | --- |
| Scale | HeightScale, WidthScale, HeadScale, BodyTypeScale, ProportionScale (not R6) |
| Accessories | asset IDs of equipped accessories |
| Classic clothing | asset IDs in Shirt, Pants, GraphicTShirt (GraphicTShirt takes a T-Shirt asset, not a decal or image, and drives a `ShirtGraphic` instance) |
| Body parts | Face, Head, Torso, arms, legs |
| Body colors | colors of individual parts |
| Animations | animation asset IDs |

## Workflow
1. Create a description from the user's character (`Humanoid:GetAppliedDescription()`), an outfit ID or a user ID.
2. Modify the properties.
3. Apply it to one character, all current player characters, or all spawning characters.

Use an up-to-date description of that specific humanoid from `GetAppliedDescription()`. Changing assets on a character while also changing the HumanoidDescription might lead to undefined behavior.

## API names
| Guide name | Current reference |
| --- | --- |
| Humanoid:ApplyDescription() | superseded by ApplyDescriptionAsync() |
| Players:GetHumanoidDescriptionFromUserId() | superseded by GetHumanoidDescriptionFromUserIdAsync() |
| Players:GetHumanoidDescriptionFromOutfitId() | superseded by GetHumanoidDescriptionFromOutfitIdAsync() |
| Player:LoadCharacterWithHumanoidDescription() | superseded by LoadCharacterWithHumanoidDescriptionAsync() |

`ApplyDescriptionAsync` caches a copy of the description. If `UseAvatarSettings` is true, avatar rules are applied (the description's AvatarRules child or the experience's Avatar Settings). `ApplyDescriptionResetAsync` always ensures the character reflects the description, even after external changes.

For all spawning characters, the guide sets `Players.CharacterAutoLoads = false` and loads each player with the description. With auto-loading off, characters do not respawn either, so your code must also trigger the reload after death, for example after `Players.RespawnTime`.

## Layered accessories on non-R15
- Target model (body) has `WrapTarget` on meshes that others wrap around.
- Layering model (clothing or accessory) has `WrapLayer`.
- Outer cage of the target and inner and outer cages of the layering model have matching UV maps.
- Non-R15 targets or targets without a Humanoid need a `Weld` with Part0 and Part1 linking the accessory MeshPart to the model. For R15 with a Humanoid the weld is created automatically.

## Serialized edits (`--!strict`)
```luau
--!strict
-- ModuleScript in ServerScriptService: the single writer for appearances.
local busy: { [Humanoid]: boolean } = {}

-- edit must not yield.
return function(humanoid: Humanoid, edit: (HumanoidDescription) -> ()): boolean
	while busy[humanoid] do
		task.wait()
	end
	busy[humanoid] = true
	local ok, err = pcall(function()
		local description = humanoid:GetAppliedDescription()
		edit(description)
		humanoid:ApplyDescriptionAsync(description)
	end)
	busy[humanoid] = nil
	if not ok then
		warn("appearance edit failed:", err)
	end
	return ok
end
```

```luau
--!strict
-- Script in ServerScriptService: add a hat while keeping each player's own avatar.
local Players = game:GetService("Players")
local editAppearance = require(game:GetService("ServerScriptService"):WaitForChild("EditAppearance")) :: any

local HAT_ID = "0" -- replace with the accessory asset ID
local tracked: { [Player]: boolean } = {}

local function addHat(character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	editAppearance(humanoid, function(d: HumanoidDescription)
		local hats = d.HatAccessory
		if hats == "" then
			d.HatAccessory = HAT_ID
		elseif not table.find(string.split(hats, ","), HAT_ID) then
			d.HatAccessory = hats .. "," .. HAT_ID
		end
	end)
end

local function onPlayerAdded(player: Player)
	if tracked[player] then
		return
	end
	tracked[player] = true
	player.CharacterAppearanceLoaded:Connect(addHat)
	if player.Character and player:HasAppearanceLoaded() then
		addHat(player.Character)
	end
end

Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(function(player)
	tracked[player] = nil
end)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayerAdded, player)
end
```


## Outfit example (`--!strict`)
```luau
--!strict
-- Script in ServerScriptService: apply an outfit to an NPC humanoid.
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local OUTFIT_ID = 0 -- replace with an outfit ID

local npc = Workspace:WaitForChild("ShopKeeper") :: Model
local humanoid = npc:WaitForChild("Humanoid") :: Humanoid

local ok, description = pcall(function()
	return Players:GetHumanoidDescriptionFromOutfitIdAsync(OUTFIT_ID)
end)
if ok and description then
	local applied, err = pcall(function()
		humanoid:ApplyDescriptionResetAsync(description)
	end)
	if not applied then
		warn("ApplyDescriptionResetAsync failed:", err)
	end
else
	warn("Could not load outfit:", description)
end
```

## Sources
- https://create.roblox.com/docs/characters/appearance
- https://create.roblox.com/docs/reference/engine/classes/Humanoid
- https://create.roblox.com/docs/reference/engine/classes/HumanoidDescription
- https://create.roblox.com/docs/reference/engine/classes/Players
- https://create.roblox.com/docs/reference/engine/classes/Player
