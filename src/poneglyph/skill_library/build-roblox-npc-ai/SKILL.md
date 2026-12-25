---
name: build-roblox-npc-ai
description: "Build Roblox NPCs and enemies that walk around obstacles, notice players, chase, attack, give up and return: pathfinding, state machine, perception, stuck detection, one shared scheduler, boss patterns and performance with many NPCs. Use for zombies, guards, animals, companions, shopkeepers and bosses."
metadata:
  version: "1.0.0"
  tags: "roblox-npc-ai, roblox, pathfinding, enemies, state-machine, mobs, bosses"
  requires: "code-reading, code-editing"
  example-task: "Make zombies in my Roblox game that patrol, chase players around walls and do not get stuck."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox NPC AI

A good opponent is not clever but **readable**: the player sees what it wants, has time to react, and notices when it gives up.

## States before code

```text
Idle ──sees/hears──▶ Chase ──in reach──▶ Attack
  ▲                    │                    │
  └──── Return ◀── lost for 4 s / too far ◀─┘
```

Write for each state: what it does, what ends it, what the player sees. Exactly one state at a time, stored in one table per NPC. The kind of behaviour is data: hostile hunts, shy flees, neutral only defends itself. A new kind then needs a new entry and no new script.

**Limits make it fair:** sight range, angle of view, line of sight by raycast, a leash (maximum distance from its place) and a time after which it loses interest. Choose the target by distance, and change it only for a clearly better one, or the NPC jitters
between two players.

## One loop for all

Do not put a `while true` into every NPC. One server module goes through all of them, about 5 to 10 times per second, and spreads expensive work:

- NPCs without a player within about 150 studs rest: no pathfinding, no search.
- Recalculate a path at most every 0.5 seconds, and only when the target has moved some studs.
- If there is free sight and the ground is level, go straight there without pathfinding.

## Following a path

```lua
local PathfindingService = game:GetService("PathfindingService")

local function computePath(npc, goal: Vector3)
	if npc.computing then
		return
	end
	npc.computing = true
	task.spawn(function()
		local path = PathfindingService:CreatePath({
			AgentRadius = npc.radius,
			AgentHeight = npc.height,
			AgentCanJump = npc.canJump,
		})
		local ok = pcall(function()
			path:ComputeAsync(npc.root.Position, goal)
		end)
		npc.computing = false
		if not npc.model.Parent then
			return -- died while the path was being computed
		end
		if ok and path.Status == Enum.PathStatus.Success then
			npc.waypoints = path:GetWaypoints()
			npc.nextIndex = 2 -- the first point is where it stands
		else
			npc.waypoints = nil
		end
	end)
end

local function follow(npc)
	local waypoint = npc.waypoints and npc.waypoints[npc.nextIndex]
	if not waypoint then
		return
	end
	local offset = waypoint.Position - npc.root.Position
	if Vector3.new(offset.X, 0, offset.Z).Magnitude < 3 then
		npc.nextIndex += 1
		return
	end
	if waypoint.Action == Enum.PathWaypointAction.Jump then
		npc.humanoid.Jump = true
	end
	npc.humanoid:MoveTo(waypoint.Position)
end
```

- `MoveTo` gives up after 8 seconds, therefore call it again in each step.
- Measure only the horizontal distance to a waypoint, because its height often does not match.
- **Stuck:** moved less than 2 studs in one second although it should walk? Calculate a new path, jump, then choose another goal. As a last step let it disappear out of sight and appear elsewhere.
- Doors, danger zones and preferred ways: `PathfindingModifier` with a label and `Costs`. Ladders, gaps and teleports: `PathfindingLink`.
- Studio can show the navigation mesh. Look at it before you change code; gaps are often in the map.
- Walls need collision, or the path goes through them.

## In buildings

These errors come from a finished game with flying bots (see `lessons-from-a-roblox-co-op-shooter`):

- Eye and muzzle stick out of the body and may be inside a wall. Cast a ray from the middle of the body to the eye first; if it hits something, look and shoot from the middle.
- A search for ground that finds nothing returns `nil`, never the own height. Otherwise a hovering bot climbs up a wall.
- Doors and corridors are wider than the widest bot, with a reserve. The first one in a narrow entrance must move on when others wait behind it.
- With several floors, check for each distance whether height counts.

## Network and performance

- Set `root:SetNetworkOwner(nil)` for enemies (the root must not be anchored). Otherwise a nearby client takes over the physics, which stutters and invites cheating.
- NPCs do not collide with each other: own collision group.
- Switch off unneeded `Humanoid` states. A humanoid costs a lot; for more than about 50 moving figures use models without humanoids that clients draw.
- Play animations through an `Animator` in the model.

## Attack and boss

Announce, hit, open: a visible and audible preparation of at least 0.4 seconds, damage only if the target is still in reach, then a break. A boss has three to five patterns, each with its own announcement, and changes them at fixed health marks. Choose
the next one with weights and never the same three times.

## Test

Close a door behind it, stand on a table, run round a pillar, leave during its attack, 60 NPCs with 8 players, NPC falls off the world, target dies while it is jumping. Show state and path in a test view.

## Sources

- Roblox Creator Docs: [Pathfinding](https://create.roblox.com/docs/characters/pathfinding), [Humanoid:MoveTo](https://create.roblox.com/docs/reference/engine/classes/Humanoid#MoveTo),
  [NPC kit](https://create.roblox.com/docs/resources/npc-kit)
- Hunter with stuck detection: [sounder](https://github.com/MaxQiisagayassrigger/sounder) (MIT). Shared scheduler and behaviour as data:
  [SurvivorCore](https://github.com/TemujinCalidius/SurvivorCore) (MIT)
