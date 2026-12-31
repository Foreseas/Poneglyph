---
name: build-roblox-2d-and-top-down-games
description: "Build a 2D side-scroller, platformer, top-down or isometric game in Roblox: a fixed camera with or without the orthographic beta, keeping characters and objects on a plane with PlaneConstraint, controls for a flat view, aiming at the pointer, sprites on parts, level layout in layers, and games made only from 2D interface. Use for platformers, twin-stick, isometric and retro-style games."
metadata:
  version: "1.0.0"
  tags: "roblox-2d, roblox, side-scroller, top-down, isometric, platformer, orthographic-camera, planeconstraint"
  requires: "code-reading, code-editing"
  example-task: "Make a 2D side-scrolling platformer in Roblox where the character can only move left and right and the camera looks from the side."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio; the orthographic camera was a Studio beta at that date"
---

# Build Roblox 2D and top-down games

Roblox is a 3D engine, and a 2D game in it is a 3D game seen from one side with one direction taken away. Three things make it: the camera, the plane and the controls.

**This page covers the view, not the game.** Which view (side, top-down, isometric or interface only), what the game is about, its art and its controls come from the person's request; a side-view sample below does not mean they want a platformer. Set up the view they asked for and build their game on it. Camera distances, angles and smoothing are example values: tune them to the level and the character size, and say what you set.

## The camera

Each player has their own camera, so set it in a client script.

```lua
-- LocalScript: side view that follows the character
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

-- Example values: tune them to the size of the level and the character.
local DISTANCE = 60
local HEIGHT = 6
local camera = workspace.CurrentCamera
camera.CameraType = Enum.CameraType.Scriptable
camera.FieldOfView = 30 -- narrow angle: little perspective

local focus: Vector3? = nil

RunService:BindToRenderStep("SideCamera", Enum.RenderPriority.Camera.Value, function(dt)
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root then
		return
	end
	local target = root.Position + Vector3.new(0, HEIGHT, 0)
	focus = if focus then focus:Lerp(target, 1 - math.exp(-8 * dt)) else target
	camera.CFrame = CFrame.lookAt(focus + Vector3.new(0, 0, DISTANCE), focus)
end)
```

- Side view: camera on the Z axis looking at the play plane. Top-down: camera above, looking down, with a fixed "up" (`CFrame.lookAt(focus + Vector3.new(0, DISTANCE, 0), focus, Vector3.new(0, 0, -1))`). Isometric: about 35 to 45 degrees down and 45 degrees around, as a start.
- **Perspective:** a narrow field of view from far away looks nearly flat and works in published games. True flat projection is `camera.ProjectionType = Enum.ProjectionType.Orthographic` with `OrthographicSize` for zoom; in December 2026 that was a Studio beta that published games could not use. Check its state before you build on it, and tell the person that it needs the beta switched on.
- Follow with a little smoothing and look ahead in the direction of movement. Clamp the camera to the level bounds so it never shows the void.
- Keep the camera far enough that the near clip plane does not cut objects.

## The plane

Characters and physical objects must not drift towards or away from the camera.

- Add a `PlaneConstraint` between one attachment that defines the plane (on an anchored part of the level, its primary axis along the plane's normal) and an attachment on the object. For characters, add it on the server in `CharacterAdded`, to the `HumanoidRootPart`.
- Loose objects that should not tip out of the plane also get an `AlignOrientation` with `AlignType = PrimaryAxisParallel`, one-attachment mode and `RigidityEnabled`. Characters do not need it; their controller keeps them upright and must be able to turn left and right.
- Side view: the plane is vertical and gravity works inside it, so things fall and stack as usual. Top-down: the plane is horizontal at the height of the bodies' centres and the floor's friction slows them.
- One plane attachment serves every object of the level.

All physics keeps working on the plane: collisions, materials, joints, moving platforms.

## Controls

- **Side view:** only left and right. With the default character scripts the camera decides what "forward" means, so drive movement yourself: read the move input and call `humanoid:Move(Vector3.new(x, 0, 0))` each frame, or set up input actions for left, right and jump. Turn off the default camera controls and mouse lock.
- **Top-down:** movement in world directions, independent of the camera: up on the stick is always north.
- **Aiming at the pointer:** intersect the ray from `camera:ViewportPointToRay(x, y)` with the play plane and turn the character towards that point. On gamepad use the right stick direction, on touch a second thumb stick or the nearest target.
- Jumps in a platformer want tuning, if the game is one: higher gravity, short hop when the button is released early, a few frames of forgiveness after leaving an edge and before landing. These three make the difference between stiff and good.

## Art

- Use the art style the person chose. 3D parts and meshes seen from the side are the easiest: build the level as a thin slice.
- For drawn art, put the picture on a part that also is the collider: a `SurfaceGui` with an `ImageLabel` if it should rotate with the object, a `BillboardGui` if it should stay upright and crisp. Make the part transparent and keep its shape near the outline of the picture.
- Depth by layers: gameplay plane, a decoration layer in front and several behind at growing distance. With a narrow field of view, far layers scroll slower by themselves.
- Animated sprites: a sprite sheet with `ImageRectOffset` and `ImageRectSize`, stepped by a timer.
- Lighting can stay simple; many 2D styles look best with soft, even light and strong colours.

## Interface-only games

Puzzle, card, idle and board games can live entirely in a `ScreenGui` without any 3D world. Then: logic on the server as always, layout with scale and aspect ratio constraints for every screen, input through buttons. There is no physics; movement is tweens and your own maths. Hide the character or keep it in a small lobby.

## Multiplayer

Other players are on the same plane. Decide whether characters collide (crowds block platforms; a collision group that makes players pass through each other is usual) and how the camera behaves in co-op: follow the own character, or frame all players and zoom out.

## Test

Narrow and wide screens, phone in landscape, a character pushed by a physics object, the edge of the level, and respawn. The camera must come back to the character at once.

## Sources

- Roblox Creator Docs: [Use 2D physics in your experience](https://create.roblox.com/docs/physics/2d-physics),
  [Customize the camera](https://create.roblox.com/docs/workspace/camera),
  [Camera](https://create.roblox.com/docs/reference/engine/classes/Camera) (ProjectionType, OrthographicSize, ViewportPointToRay),
  [In-game UI containers](https://create.roblox.com/docs/ui/in-experience-containers)
