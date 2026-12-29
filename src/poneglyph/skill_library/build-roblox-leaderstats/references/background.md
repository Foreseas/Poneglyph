# Build Roblox leaderstats — Background

## PlayerList views
| View | Rankings |
| --- | --- |
| Here | Session rankings for players in the current server, from `leaderstats`. |
| Friends | Persistent rankings among a player's friends who have played the experience. |
| Global | Persistent rankings across players in the experience. |

Friends and Global read from an ordered data store registered in Creator Hub. The ordered data store stays the source of truth; the experience writes scores from the server, and the platform only reads them. Only a registered, active leaderboard appears in those views. Deactivating a leaderboard hides it but does not delete the data store or scores.

## leaderstats setup
1. Server `Script` in `ServerScriptService`, connected to `Players.PlayerAdded`.
2. `Folder` named `leaderstats` (all lowercase) parented to the player.
3. Value objects parented to the folder; the `Name` is the column title, `Value` the displayed value.

## Ordering
- Insertion order.
- Child `BoolValue` `IsPrimary` = true: stat first.
- Child `NumberValue` `Priority`: higher first; default 0.
- `IsPrimary` takes precedence over `Priority`; multiple primary stats are ordered by `Priority`.

## Pickup example (`--!strict`)
```luau
--!strict
-- Script inside a pickup part: add Gold to the player who touches it.
local Players = game:GetService("Players")

local pickup = script.Parent :: BasePart
local collected = false

pickup.Touched:Connect(function(otherPart: BasePart)
	if collected then
		return
	end
	local character = otherPart.Parent :: Model?
	local player = if character then Players:GetPlayerFromCharacter(character) else nil
	local humanoid = if character then character:FindFirstChildOfClass("Humanoid") else nil
	-- A touch is not proof of a pickup: require the player's own living character and real proximity.
	if not player or not humanoid or humanoid.Health <= 0 or otherPart.Parent ~= player.Character then
		return
	end
	if (otherPart.Position - pickup.Position).Magnitude > pickup.Size.Magnitude + 4 then
		return
	end
	local leaderstats = player:FindFirstChild("leaderstats")
	local gold = if leaderstats then leaderstats:FindFirstChild("Gold") else nil
	if gold and gold:IsA("IntValue") then
		collected = true -- mark before crediting, with no yield in between
		gold.Value += 10
		pickup:Destroy()
	end
end)
```

## Sources
- https://create.roblox.com/docs/players/leaderboards
- https://create.roblox.com/docs/reference/engine/classes/StarterGui
