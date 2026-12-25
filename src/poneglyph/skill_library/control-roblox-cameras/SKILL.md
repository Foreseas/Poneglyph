---
name: control-roblox-cameras
description: "Script Roblox cameras: over-the-shoulder, top-down, side view, first person, lock-on, spectating, cutscenes, shake and field of view, with walls, smoothing and handing control back. Use for custom cameras, camera bugs, spectate mode and cinematic sequences."
metadata:
  version: "1.0.0"
  tags: "roblox-camera, roblox, top-down, side-scroller, cutscene, first-person, over-the-shoulder"
  requires: "code-reading, code-editing"
  example-task: "Give my Roblox game a top-down camera and a short cutscene before the boss."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Control Roblox cameras

First ask whether settings are enough. The built-in camera already solves walls, touch, gamepad, zoom and vehicles. Every camera of your own must solve them again.

## Without a script

In `StarterPlayer`: `CameraMode` (first person), `CameraMinZoomDistance` and `CameraMaxZoomDistance`, `DevCameraOcclusionMode` (`Zoom` moves closer, `Invisicam` makes walls transparent), `DevComputerCameraMovementMode` and `DevTouchCameraMovementMode`.
Slightly over the shoulder: `Humanoid.CameraOffset`. Following another object: `Camera.CameraSubject`.

## Own camera

```lua
-- LocalScript in StarterPlayerScripts: top-down camera
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local OFFSET = Vector3.new(0, 45, 22)
local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local focus: Vector3? = nil

local function update(dt: number)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	-- independent of the frame rate: 1 - exp(-speed * dt), not a fixed Lerp value
	local alpha = 1 - math.exp(-12 * dt)
	focus = if focus then focus:Lerp(root.Position, alpha) else root.Position
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.lookAt(focus + OFFSET, focus)
	camera.Focus = CFrame.new(focus)
end

RunService:BindToRenderStep("TopDownCamera", Enum.RenderPriority.Camera.Value, update)
```

- **Once per picture, after the character:** `BindToRenderStep` with camera priority. In `Heartbeat` the picture trembles.
- Set `Focus` too, because detail and streaming look at it.
- After respawning, Roblox may reset `CameraType`; therefore set it in the loop or on `CharacterAdded`.
- When moving with a top-down camera, turn the input into world directions, and check it with a stick and with keys.

## Views

| View | Watch out for |
| --- | --- |
| Over the shoulder | aim from the middle of the screen, then check from the weapon whether something is in between |
| Top-down | roofs fade out when somebody is inside; show enemies at the edge |
| Side view | keep movement in one plane, look ahead in the walking direction |
| First person | field of view 70 to 90, own arms model, little swaying |
| Lock-on | camera between player and target, end at a distance or behind a wall |

**Walls:** cast a ray, better a `Spherecast`, from the character to the wished position and move the camera in front of the hit. Pull in at once and go out slowly.

## Cutscenes

1. Mark positions with invisible parts in the map, not with numbers in code.
2. Store the present state, set `Scriptable`, hide the interface, protect the player on the server.
3. Move with `TweenService` between the points and wait for the end.
4. **Always give control back**, also after an error, skipping or dying: one function `restore()` that every way out calls.

Offer skipping. Under five seconds for repeated scenes. A client cannot see parts that are not streamed in: call `player:RequestStreamAroundAsync(position)` on the server first.

## Effects

- **Shake:** a value between 0 and 1 that falls over time, squared, times smooth noise (`math.noise`). Add it to the finished camera position and never accumulate it.
- **Field of view:** 5 to 10 degrees more when sprinting or on a big hit, back softly.
- With `GuiService.ReducedMotionEnabled` leave out shaking, swaying and rapid zooming, and offer a setting. Some players feel sick from it.

## Spectating

Set `CameraSubject` to the other player's humanoid, buttons for next and back, a list of living participants only, and move on when the person watched leaves. With streaming, the server also sets `player.ReplicationFocus` to the watched character,
otherwise the world around them is missing.

## Test

Respawn, enter and leave a vehicle, narrow corridor, 30 and 144 frames per second, phone, gamepad, tablet upright, death in the middle of a cutscene.

## Sources

- Roblox Creator Docs: [Customize the camera](https://create.roblox.com/docs/workspace/camera),
  [Raycasting](https://create.roblox.com/docs/workspace/raycasting), [Instance streaming](https://create.roblox.com/docs/workspace/streaming)
