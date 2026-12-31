---
name: build-roblox-minimaps-and-waypoints
description: "Guide players through a Roblox map with a minimap, compass, objective markers and arrows at the screen edge: a map image with world-to-map maths, rotating with the player, icons for players and goals, markers that stick to the screen border when the target is off screen, distance text and a path on the ground. Use when players get lost or cannot find quests, friends or shops."
metadata:
  version: "1.0.0"
  tags: "roblox-minimap, roblox, waypoint, objective-marker, compass, off-screen-indicator, navigation"
  requires: "code-reading, code-editing"
  example-task: "Add a quest marker to my Roblox game that points to the target even when it is off screen and shows the distance."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game development practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox minimaps and waypoints

Start with the cheapest thing that solves the problem. Most games need a marker, some need a compass, few need a minimap.

| Problem | Tool |
| --- | --- |
| "Where is my next goal?" | one marker that also works off screen |
| "Which direction is the town?" | a compass strip at the top |
| "Where am I in this big world, where are my friends?" | a minimap or a full map screen |
| "How do I get there through this maze?" | a path on the ground |

If the person asked for one of these by name, build that one. Use the table when they only described the problem.

## Screen-edge marker

One `ImageLabel` (an icon) with a `TextLabel` for the distance, in a ScreenGui. Each frame:

```lua
-- Client
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local MARGIN = 48 -- pixels kept free at the screen edge, an example value
local camera = workspace.CurrentCamera
local marker = script.Parent:WaitForChild("Marker") -- ImageLabel, AnchorPoint 0.5, 0.5
local distanceLabel = marker:WaitForChild("Distance")
local target: Vector3? = nil -- set this from your quest code

RunService.RenderStepped:Connect(function()
	local root = Players.LocalPlayer.Character and Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
	if not target or not root then
		marker.Visible = false
		return
	end
	local viewport = camera.ViewportSize
	local point, onScreen = camera:WorldToViewportPoint(target)
	local position = Vector2.new(point.X, point.Y)
	local centre = viewport / 2
	if point.Z < 0 then
		position = centre - (position - centre) -- behind the camera: mirror
	end
	local inside = onScreen
		and position.X > MARGIN and position.X < viewport.X - MARGIN
		and position.Y > MARGIN and position.Y < viewport.Y - MARGIN
	if not inside then
		local direction = position - centre
		if direction.Magnitude < 1 then
			direction = Vector2.new(0, 1)
		end
		local scale = math.min(
			(centre.X - MARGIN) / math.abs(direction.X),
			(centre.Y - MARGIN) / math.abs(direction.Y)
		)
		position = centre + direction * scale
		marker.Rotation = math.deg(math.atan2(direction.Y, direction.X)) + 90
	else
		marker.Rotation = 0
	end
	marker.Position = UDim2.fromOffset(position.X, position.Y)
	marker.Visible = true
	distanceLabel.Text = `{math.floor((target - root.Position).Magnitude)} m`
end)
```

- The ScreenGui needs `IgnoreGuiInset = true`, otherwise the marker sits a little too low.
- Hide the marker when the player is within a few studs, and fade it when it covers what the player aims at.
- One active objective at a time. Five markers are five things to ignore.

## Compass

A horizontal strip with N, E, S, W and icons. The angle of the camera gives the offset: `math.atan2(-look.X, -look.Z)` of the camera's look vector, mapped to pixels. Each objective's icon sits at the angle between camera direction and target direction. Cheap, and it never hides the world.

## Minimap

**The picture.** Take a top-down image of the map once: in Studio with an orthographic or very high camera, or draw it. Upload it as an image. Do not render the live world in a `ViewportFrame` every frame; that draws the map twice.

**The maths.** Note the world rectangle the image covers: `minX`, `minZ`, `sizeX`, `sizeZ`.

```lua
local function worldToMap(position: Vector3): Vector2
	return Vector2.new((position.X - minX) / sizeX, (position.Z - minZ) / sizeZ) -- 0 to 1
end
```

**The window.** A round or square frame with `ClipsDescendants = true` (use a `UICorner` and a `CanvasGroup` for a round one). Inside it the large map image. Move the image so that the player's map point is at the frame's centre; scale it for zoom.

**Rotation.** Either north is always up and the player arrow turns, or the map turns and the arrow points up. A turning map is easier while walking; a fixed one is easier for learning the world. For a turning map, put the image in a holder, rotate the holder by the camera angle and keep icon labels upright by counter-rotating them.

**Icons.** Own arrow in the centre, plus what players of this game look for, such as team mates, shops or quest goals. Clamp far goals to the rim of the minimap so they still show the direction. Positions of other players exist on the client anyway for nearby characters; for far ones with streaming on, the server sends rough positions a few times per second, and only for those the player may see (team, friends).

**Full map.** The same image and maths in a large window, with drag, zoom and a tap to set a personal waypoint.

## Path on the ground

- A `Beam` between attachments along the route, with a moving arrow texture, visible only to that player (create it on the client).
- Get the route from `PathfindingService:CreatePath():ComputeAsync(from, to)` and read the waypoints. Recompute when the player strays, not every frame.
- Short guidance is enough: show the next stretch (for example 60 studs), not the whole way.

## Rules

- Guidance is for goals, not for secrets. Leave things to find.
- Minimap in a corner away from thumbs: top right on phones is usual. Size about a fifth of the screen height.
- Let players switch it off, and hide it in menus and cutscenes.
- Update icons of others at 5 to 10 times per second; only the own arrow needs every frame.

## Sources

- Roblox Creator Docs: [Camera](https://create.roblox.com/docs/reference/engine/classes/Camera) (WorldToViewportPoint),
  [Beams](https://create.roblox.com/docs/effects/beams),
  [Pathfinding](https://create.roblox.com/docs/characters/pathfinding),
  [On-screen UI containers](https://create.roblox.com/docs/ui/on-screen-containers)
