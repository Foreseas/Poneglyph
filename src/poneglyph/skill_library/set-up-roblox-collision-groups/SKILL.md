---
name: set-up-roblox-collision-groups
description: "use this when parts or characters in a Roblox game should pass through some objects but not others — registering collision groups with Workspace:RegisterCollisionGroup, setting which groups collide with CollisionGroupSetCollidable, assigning BasePart.CollisionGroup, using the Studio Collision Groups editor, stopping characters from colliding with each other, using NoCollisionConstraint for two specific parts, and the StudioSelectable group for plugin selection (Kollisionsgruppen, Kollision deaktivieren, Spieler laufen durcheinander, durch Wände, CollisionGroup, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): workspace/collisions (collision filtering, Default group, editor under Window > 3D, registering in one script to avoid races, CollisionGroupSetCollidable, assigning CollisionGroup, one group per object, StudioSelectable, NoCollisionConstraint, disabling character collisions example), reference/engine/classes/WorldRoot (RegisterCollisionGroup, CollisionGroupSetCollidable, CollisionGroupsAreCollidable, GetRegisteredCollisionGroups, IsCollisionGroupRegistered, RenameCollisionGroup, UnregisterCollisionGroup). 2026-12-29: setup now registers the group only if needed and assigns players and characters that are already present."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; collision behaviour and the Studio editor were not tried in Studio"
  resources: "references/background.md"
  tags: "roblox, collision-groups, physics, collisions, nocollisionconstraint, characters, physicsservice"
  example-task: "Make players walk through each other, let projectiles pass through doors, and keep large invisible checkpoint parts from being selected in Studio."
---
# Set up Roblox collision groups

## When to use / not
- Use when groups of parts must ignore each other, for example players among themselves, projectiles and doors, or NPCs among themselves.
- Use when collision rules are spread over several scripts or parts end up in the wrong group.
- Not for moving parts with constraints (mover constraints, elevators, doors).
- Not for filtering raycasts or overlap queries in general (see `query-roblox-world-with-raycasts-and-overlap`); those can take a collision group as a filter.
- Never rely on collision groups as a security boundary; clients can move their own character, so gameplay rules still need server checks.

## Steps
1. **Know the default:** `Workspace` stores its collision groups. Every `BasePart` belongs to the **Default** group unless assigned to another. Default cannot be renamed or deleted. By default, objects in all groups collide with each other. Parts in non-colliding groups pass through each other completely.
2. **Register groups once:** call `workspace:RegisterCollisionGroup(name)` for each group in a single script. Scripts are not guaranteed to run in a fixed order, so registering across several scripts can cause a race where a group is missing.
3. **Set interactions:** `workspace:CollisionGroupSetCollidable(groupA, groupB, false)` stops collisions between two groups; `true` enables them. `CollisionGroupsAreCollidable(a, b)` reads the current state.
4. **Assign parts:** set `part.CollisionGroup = "GroupName"` with a registered name. An object belongs to only one collision group at a time; assigning a new group removes it from the old one.
5. **Use the editor if preferred:** open the **Collision Groups** editor from **Window** > **3D**. **Add Group** creates a group; unchecking a box in list or table view disables collisions between two groups; the ⊕ button of a row assigns selected parts.
6. **Characters:** for characters, assign the group to existing `BasePart` descendants and connect `character.DescendantAdded` so parts added later (accessories, tools) get the group too. Connect `CharacterAdded` for each player.
7. **Two specific parts:** for a single pair, such as a vehicle wheel and its chassis, a `NoCollisionConstraint` avoids group setup; connected parts do not collide with each other but still collide with other objects.
8. **Studio selection:** Studio uses collision filtering for viewport selection. A group that does not collide with **StudioSelectable** is ignored when clicking in the viewport, useful for large invisible trigger parts. Plugin code can set `RaycastParams.CollisionGroup = "StudioSelectable"` to match this behaviour.
9. **WorldModels:** a `WorldModel` can manage its own collision groups separately from `Workspace`, or use the workspace groups for queries with `UseWorkspaceCollisionGroups = true`.

## Pitfalls
- Registering groups in several scripts and hitting a race condition.
- Assigning a group name that was never registered.
- Setting only the parts present at spawn and missing accessories or tools added later.
- Expecting one part to belong to several groups.
- Using collision groups for two parts where a `NoCollisionConstraint` is simpler.

```luau
--!strict
-- Server Script: players pass through each other.
local Players = game:GetService("Players")

local CHARACTERS = "Characters"
if not workspace:IsCollisionGroupRegistered(CHARACTERS) then
	workspace:RegisterCollisionGroup(CHARACTERS)
end
workspace:CollisionGroupSetCollidable(CHARACTERS, CHARACTERS, false)

local function assign(descendant: Instance)
	if descendant:IsA("BasePart") then
		descendant.CollisionGroup = CHARACTERS
	end
end

local function onCharacterAdded(character: Model)
	for _, descendant in character:GetDescendants() do
		assign(descendant)
	end
	character.DescendantAdded:Connect(assign)
end

local function watchPlayer(player: Player)
	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then
		onCharacterAdded(player.Character)
	end
end

Players.PlayerAdded:Connect(watchPlayer)
for _, player in Players:GetPlayers() do
	watchPlayer(player)
end
```

Background, API list and sources: [references/background.md](references/background.md).
