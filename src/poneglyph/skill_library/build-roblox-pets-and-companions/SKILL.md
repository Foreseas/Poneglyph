---
name: build-roblox-pets-and-companions
description: "Build pets and companions that follow players in Roblox: pets as data with unique ids, equip limits and bonuses computed on the server, followers moved on each client without physics, formation behind the player, hop and float motion, names, levels and merging, and limits when many players have many pets. Use for pet systems, followers, mounts and pets that lag or get stuck."
metadata:
  version: "1.0.0"
  tags: "roblox-pets, roblox, pet-system, follower, companion, equip-best, pet-follow"
  requires: "code-reading, code-editing"
  example-task: "Add pets to my Roblox simulator that follow the player in a row and multiply coin gains."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game development practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox pets and companions

A pet is two separate things: a **record** on the server that says what the player owns (and which bonus it gives, if any), and a **model** on each client that walks behind the player. Keep them apart and pets cost almost nothing.

Pet kinds, fields, slot numbers and bonuses come from the person's request and the game's existing data. The names and numbers below are placeholders. Purely cosmetic pets need only the record, the equipped list and the follower.

## The record

```lua
-- part of the player's saved data (ids and kinds are placeholders; level, xp, name and shiny are optional fields)
local data = {
	pets = {
		["p_8f3a"] = { kind = "KindA", level = 3, xp = 40, name = "", shiny = false },
		["p_91c2"] = { kind = "KindB", level = 1, xp = 0, name = "", shiny = true },
	},
	equipped = { "p_8f3a", "p_91c2" },
}
```

- Every pet has its own id (`HttpService:GenerateGUID(false)` or a counter in the save). Two pets of the same kind are two records. That is what makes trading, merging and deleting safe.
- Kinds live in a table: base multiplier, rarity, model name. Never rename a kind after release.
- If pets give a bonus, the server computes it from the equipped list whenever it changes, and stores the result. The gain code reads that one number.
- Limits: equipped slots (many pet games use 3 to 8) and storage. Take the numbers from the request or choose ones that fit the game, and check both on the server.
- "Equip best" sorts by the pet's real bonus on the server and replaces the list in one step.

## Tell the clients

The server publishes only what a model needs: per player the equipped pets' ids, kinds and looks. A folder of small `Configuration` objects with attributes under the player works well, because it replicates and fires events by itself. No pet parts are created on the server.

## The follower (client)

Each client builds models for the pets of players that are near and moves them every frame.

```lua
-- Client: place pets in rows behind their owner
-- example values; tune them to the size of this game's pets
local SPACING = 4
local PER_ROW = 3
local DISTANCE_BEHIND = 4
local FOLLOW_SPEED = 8 -- higher is snappier
local HOP_HEIGHT = 0.6

local function targetFor(rootCFrame: CFrame, index: number): Vector3
	local row = math.floor((index - 1) / PER_ROW)
	local column = (index - 1) % PER_ROW
	local x = (column - (PER_ROW - 1) / 2) * SPACING
	local z = DISTANCE_BEHIND + row * SPACING
	return (rootCFrame * CFrame.new(x, 0, z)).Position
end

local function step(pet: Model, rootCFrame: CFrame, index: number, dt: number, params: RaycastParams)
	local target = targetFor(rootCFrame, index)
	local ground = workspace:Raycast(target + Vector3.new(0, 8, 0), Vector3.new(0, -30, 0), params)
	if ground then
		target = ground.Position
	end
	local current = pet:GetPivot().Position
	local alpha = 1 - math.exp(-FOLLOW_SPEED * dt) -- same feel at every frame rate
	local position = current:Lerp(target, alpha)
	local hop = math.abs(math.sin(os.clock() * 8 + index)) * HOP_HEIGHT
	local lookAt = Vector3.new(rootCFrame.Position.X, position.Y, rootCFrame.Position.Z)
	if (lookAt - position).Magnitude > 0.1 then
		pet:PivotTo(CFrame.lookAt(position + Vector3.new(0, hop, 0), lookAt + Vector3.new(0, hop, 0)))
	end
end
```

- Pet models are anchored, with `CanCollide`, `CanQuery` and `CanTouch` off. No physics, no humanoid, no pathfinding.
- Hop only while the owner moves; flying pets use a slow sine up and down instead and skip the ground ray.
- If a pet is farther than about 60 studs from its target (teleport, respawn), put it there at once.
- Run all pets from one `RenderStepped` or `Heartbeat` connection, not one per pet.

## Many pets, many players

- Show all pets of the local player, and of other players only inside a radius; beyond that nothing or one pet.
- A setting "hide other players' pets" helps weak phones.
- Reuse models from a pool when lists change. Creating and destroying on every equip stutters.
- Keep pet meshes small in triangles and share textures. Thirty players with eight pets are 240 models.

## Depth

Optional features. Add only the ones the person asked for.

- **Names:** player text is filtered on the server with the text filter for broadcast before anybody sees it, and one change per minute is enough.
- **Levels:** pets gain a share of what the owner earns; the bonus grows a few percent per level, with a cap.
- **Merge or evolve:** several of a kind become one stronger one. The server checks ownership of every id, removes them and adds the result in one step.
- **Rare looks:** shiny or giant versions are the same kind with a flag and a larger multiplier.
- **Delete with care:** lock favourites, and ask before deleting the best rarity.
- Pets that come from paid random eggs fall under the rules for paid random items; see the skill for loot and random rewards.

## Mounts

A rideable pet is different: the server welds the character to a seat on a real model, and movement belongs to the vehicle or character system. Use the follower code only for decoration.

## Sources

- Roblox Creator Docs: [Raycasting](https://create.roblox.com/docs/workspace/raycasting),
  [CFrames](https://create.roblox.com/docs/workspace/cframes),
  [Properties and attributes](https://create.roblox.com/docs/scripting/attributes),
  [Text filtering](https://create.roblox.com/docs/ui/text-filtering)
