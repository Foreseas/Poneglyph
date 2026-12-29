# Create Roblox tools and weapons as Tools — Background

## Tool basics
`Tool` objects are interactive items players can equip: weapons, wands, flashlights, keys. `TextureId` is the inventory image, `ToolTip` the hover name.

Tools are stored in a `Backpack` parented to the `Player`; when equipped, the tool moves from the `Backpack` into the `Player.Character` model. So on the server, `tool.Parent == player.Character` indicates that this player has the tool equipped.

## Physical tools
- Multiple parts or meshes must be connected with `WeldConstraint`s or mechanical constraints.
- No part should be `Anchored`; otherwise the character gets stuck when picking up or equipping. Anchored pickups need a script that unanchors parts on `Equipped`.
- One part named `Handle`, a direct child of the tool, attaches to `RightHand` (R15) or `Right Arm` (R6). A single `MeshPart` can itself be named `Handle`. Multiple `Handle` parts: one is chosen randomly.
- `Tool.Grip` (`CFrame`) positions and orients the tool relative to the character.

## Non-physical tools
Occupy the inventory and respond to input, without 3D parts or `Handle`. Disable `RequiresHandle`.

## Placement
| Goal | Where | Notes |
| --- | --- | --- |
| Every player starts with it | `StarterPack` | Copied to `Backpack` on spawn, in insertion order. A `LocalScript` in `StarterPack` can reorder by moving tools through `ReplicatedStorage`. |
| Specific players | `StarterGear` | Controls which tools clone to which players. |
| World pickup | `Workspace` | Collected automatically, equipped and added to inventory. |
| Earned or purchased | `ServerStorage` (the guide shows `ReplicatedStorage`) | Clone into the player's `Backpack` on the server. Keeping templates on the server hides them from clients, and grants come from a server-side catalog. |

## Events
- `Equipped`: player selects the tool from the backpack.
- `Unequipped`: player switches or drops the tool.
- `Activated`: click, tap, or back-right gamepad trigger.
- `Deactivated`: activation input released.

The Tools guide states in its input section that tool events only fire in client-side `LocalScript`s, while its pickup example connects `Equipped` in a `Script`. The dependable pattern is to handle input in a `LocalScript` and let a server `Script` decide effects, connected by a `RemoteEvent`. The server must validate every piece of data sent from a client before using it.

## Client to server sketch (`--!strict`)
```luau
--!strict
-- Client side: LocalScript inside the Tool. It only forwards input.
local tool = script.Parent :: Tool
local remote = tool:WaitForChild("UseRequest") :: RemoteEvent

tool.Activated:Connect(function()
	remote:FireServer()
end)
```

The cooldown above lives on one tool instance. If players can get fresh copies, keep it per player on the server.

```luau
--!strict
-- ModuleScript in ServerScriptService. Call only from trusted server code.
local templates = game:GetService("ServerStorage"):WaitForChild("ToolTemplates")

local CATALOG: { [string]: string } = { wand = "MagicWand", sword = "IronSword" }
-- grantId -> { userId, toolId }, filled by trusted server code
local grants: { [string]: { userId: number, toolId: string } } = {}

local Grant = {}

function Grant.record(grantId: string, userId: number, toolId: string)
	if grants[grantId] == nil and CATALOG[toolId] then
		grants[grantId] = { userId = userId, toolId = toolId }
	end
end

function Grant.giveTool(player: Player, grantId: string): boolean
	local grant = grants[grantId]
	if not grant or grant.userId ~= player.UserId then
		return false -- unknown, already used, or someone else's grant
	end
	local template = templates:FindFirstChild(CATALOG[grant.toolId])
	local backpack = player:FindFirstChildOfClass("Backpack")
	if not template or not template:IsA("Tool") or not backpack then
		return false
	end
	grant.userId = -math.huge -- consume before cloning; the entry blocks re-recording
	template:Clone().Parent = backpack
	return true
end

return Grant
```

This ledger exists only in memory on one server. For real purchases, record the grant ID durably and idempotently in your data store.

## Sources
- https://create.roblox.com/docs/players/tools
- https://create.roblox.com/docs/reference/engine/classes/Tool
- https://create.roblox.com/docs/scripting/security/client-server-boundary
