---
name: detect-roblox-zones-and-triggers
description: "Detect when players enter, stay in or leave an area of a Roblox map: polling with overlap queries instead of Touched, one loop for all zones, enter and leave events, safe zones, area music and names, shop and capture areas, and server checks for anything that pays out. Use for regions, trigger volumes, safe zones and zones that fire twice or never end."
metadata:
  version: "1.0.0"
  tags: "roblox-zones, roblox, trigger-volume, safe-zone, region, area-detection, touched"
  requires: "code-reading, code-editing"
  example-task: "Make a safe zone in my Roblox game where players cannot be damaged, and show the area name when they enter."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio"
---

# Detect Roblox zones and triggers

A zone is an invisible part that answers one question: which players are inside right now? Ask that question on a timer. Do not try to count `Touched` and `TouchEnded`.

## Why not Touched

`Touched` fires per body part and many times, `TouchEnded` fires when one limb leaves, a seated or teleported player may never fire either, and a client can fake touches of its own character. Counting them drifts until a player is "inside" forever.

## The zone loop

Mark zone parts with a tag and an attribute for the kind. Parts are anchored, `CanCollide = false`, `Transparency = 1`, `CanQuery = true`.

The tag `Zone` and the attributes `ZoneName`, `Kind` and `Priority` are this sample's names, and `Safe` is one example kind. Use the kinds this game has and publish only what its other code reads.

```lua
-- Server: one loop for all zones
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local INTERVAL = 0.25 -- seconds between checks, an example value
local current: { [Player]: BasePart } = {}

local function zoneAt(position: Vector3): BasePart?
	local best: BasePart? = nil
	for _, instance in CollectionService:GetTagged("Zone") do
		local zone = instance :: BasePart
		local point = zone.CFrame:PointToObjectSpace(position)
		local half = zone.Size / 2
		local isInside = math.abs(point.X) <= half.X and math.abs(point.Y) <= half.Y and math.abs(point.Z) <= half.Z
		if isInside and (not best or (zone:GetAttribute("Priority") or 0) > (best:GetAttribute("Priority") or 0)) then
			best = zone
		end
	end
	return best
end

local function update(player: Player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local zone = if root then zoneAt((root :: BasePart).Position) else nil
	if zone == current[player] then
		return
	end
	current[player] = zone :: BasePart
	player:SetAttribute("Zone", if zone then zone:GetAttribute("ZoneName") else nil)
	player:SetAttribute("Safe", zone ~= nil and zone:GetAttribute("Kind") == "Safe") -- one example kind
end

Players.PlayerRemoving:Connect(function(player)
	current[player] = nil
end)

while true do
	for _, player in Players:GetPlayers() do
		update(player)
	end
	task.wait(INTERVAL)
end
```

- The test is a point in a box: cheap, exact for rotated boxes and independent of physics. For balls compare the distance with the radius; for odd shapes use `workspace:GetPartsInPart(zone, params)` with the characters as include filter.
- With many zones, first sort them into a coarse grid and test only the cells near the player.
- A death or a teleport is handled by itself: the next tick sees the new position.

## Using the result

Typical uses. Build the ones the person asked for.

- **Safe zone:** the damage function on the server checks `player:GetAttribute("Safe")` for attacker and target. Add a short delay after leaving so nobody attacks from the doorstep and steps back.
- **Area name and music:** the client listens to the `Zone` attribute of its player, shows the name for a moment and fades the music over. Nothing here needs a remote.
- **Shop or quest area:** open the interface on the client when the attribute changes; the server checks the zone again when a purchase arrives.
- **Capture point:** count players per team inside each tick; progress moves only if one team is alone.
- **Kill or damage areas:** apply damage per tick to everybody inside, with the tick time, so it does not depend on frame rate.

## Purely visual zones

Fog, post-processing or ambient sound that only the local player sees can be checked on the client with the same box test against the camera or the character. Do not use client results for anything that gives or takes.

## Edge cases

- Overlapping zones: the sample takes the zone with the highest `Priority` attribute. If a player can be in several zones that all count (a shop inside a safe town), keep a set of zones per player instead of one.
- Players in vehicles: test the vehicle seat's occupant, not the vehicle body.
- Streaming: the server sees all zones. A client-side check needs the zone part to be persistent or to tolerate its absence.
- Make zones a bit taller than the room. Jumping should not leave the shop.

## Sources

- Roblox Creator Docs: [Collisions](https://create.roblox.com/docs/workspace/collisions),
  [WorldRoot](https://create.roblox.com/docs/reference/engine/classes/WorldRoot) (GetPartsInPart, GetPartBoundsInBox),
  [CollectionService](https://create.roblox.com/docs/reference/engine/classes/CollectionService),
  [Properties and attributes](https://create.roblox.com/docs/scripting/attributes)
