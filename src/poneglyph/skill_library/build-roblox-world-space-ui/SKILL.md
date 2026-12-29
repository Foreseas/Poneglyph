---
name: build-roblox-world-space-ui
description: "use this when showing Roblox UI inside the 3D world with SurfaceGui or BillboardGui — putting UI on a part face with SurfaceGui.Face, making billboards that always face the camera, linking containers with Adornee to a BasePart or Attachment, sizing billboards in studs, offsetting with StudsOffset, making buttons clickable through PlayerGui, and controlling AlwaysOnTop, MaxDistance, Brightness and LightInfluence (Welt-UI, Billboard, SurfaceGui, Namensschild, Anzeige über Kopf, 3D-UI)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): ui/in-experience-containers (SurfaceGui face and Adornee, input only in PlayerGui and CanQuery true, scale sizing, AlwaysOnTop, Brightness 0 to 1000 and LightInfluence 0 to 1 with exceptions, SurfaceGui MaxDistance default 1000 and 0 unlimited, ZOffset, BillboardGui on BasePart or Attachment, billboard scale as studs, StudsOffset relative to camera, billboard MaxDistance 0 or inf unlimited), reference/engine/classes/SurfaceGui, reference/engine/classes/BillboardGui. 2026-12-29: BillboardGui reference checked: a button is clickable only if Active is true on both the BillboardGui and the button."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; rendering, occlusion and click input of the containers were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, ui, surfacegui, billboardgui, world-space, adornee, nameplate, 3d-ui"
  example-task: "Show a name and health bar above each Roblox character that always faces the camera, and put a clickable shop screen on a wall part."
---
# Build Roblox world-space UI

## When to use / not
- Use when UI should appear in the 3D world: screens and signs on part surfaces, or nameplates, health bars and markers that float above objects and face the camera.
- Use when buttons inside a SurfaceGui or BillboardGui do not react to clicks, or when world UI pops in, shines wrongly or shows through walls.
- Not for normal 2D interface on the screen (ScreenGui layouts, scaling, styling).
- Not for securing server actions triggered by world interaction objects.
- Never trust a click on world-space UI as proof of anything on the server; handle the resulting action like any other client request.

## Steps
1. **Choose the container:** a `SurfaceGui` renders UI on a part's surface, facing the same direction as that surface. A `BillboardGui` shows UI in 3D space that always faces the camera, useful for health meters, names and markers.
2. **Attach a SurfaceGui:** parent it to the part and set `Face`, or put it in a container such as `StarterGui` and set `Adornee` to a `BasePart` plus `Face`. `Adornee` overrides the parent association and can be changed at runtime. Right-click a part and choose **Show Orientation Indicator** to see its Front and Top faces.
3. **Attach a BillboardGui:** parent it to a `BasePart` or `Attachment`, or place it in `StarterGui` and set `Adornee` to a part or attachment, for example the head of a character.
4. **Size it:** the SurfaceGui canvas covers the whole face, so size children with scale and optionally add a `UIAspectRatioConstraint`. For a BillboardGui, the scale components of `Size` are stud sizes; `StudsOffset` shifts it on X, Y and Z relative to the camera. Enable `TextScaled` on labels inside a size-scaled billboard.
5. **Make it interactive:** buttons inside a SurfaceGui or BillboardGui receive input only if the container is in the player's `PlayerGui`, typically by placing it in `StarterGui`. For a SurfaceGui, the part's `CanQuery` must also be true. For a BillboardGui, a button is clickable only if `Active` is true on both the `BillboardGui` and the button.
6. **Control visibility:** `AlwaysOnTop` (default false) renders the container over 3D content and ignores environment lighting. `SurfaceGui.MaxDistance` defaults to 1000, and 0 means no limit. `BillboardGui.MaxDistance` defaults to 0 or inf, meaning no limit. Keep outdoor limits high enough that UI is small when it appears or disappears.
7. **Tune light and layering:** `Brightness` scales emitted light from 0 to 1000 and `LightInfluence` ranges from 0 to 1. Brightness is inaccessible in Studio and has no effect when `LightInfluence` is 1 or `AlwaysOnTop` is true. Layer several SurfaceGuis on the same face with `ZOffset`.

## Pitfalls
- Expecting clicks on a SurfaceGui that is parented to a part in Workspace instead of PlayerGui.
- Leaving `CanQuery` false on a part with an interactive SurfaceGui.
- Mixing up `StudsOffset`, which is relative to the camera, with a world-space offset.
- Setting a small `MaxDistance` outdoors so the UI pops in and out visibly.
- Changing `Brightness` while `LightInfluence` is 1 or `AlwaysOnTop` is true.

```luau
--!strict
-- LocalScript in StarterPlayerScripts: nameplate above each character's head.
local Players = game:GetService("Players")

local function addNameplate(character: Model)
	local head = character:WaitForChild("Head") :: BasePart
	if head:FindFirstChild("Nameplate") then
		return
	end
	local billboard = Instance.new("BillboardGui")
	billboard.Name = "Nameplate"
	billboard.Adornee = head
	billboard.Size = UDim2.fromScale(4, 1)
	billboard.StudsOffset = Vector3.new(0, 2.5, 0)
	billboard.AlwaysOnTop = false
	billboard.MaxDistance = 60

	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	local player = Players:GetPlayerFromCharacter(character)
	label.Text = if player then player.DisplayName else character.Name
	label.Parent = billboard
	billboard.Parent = head
end

local function watchPlayer(player: Player)
	player.CharacterAdded:Connect(addNameplate)
	if player.Character then
		addNameplate(player.Character)
	end
end

Players.PlayerAdded:Connect(watchPlayer)
for _, player in Players:GetPlayers() do
	watchPlayer(player)
end
```

Background, SurfaceGui example and sources: [references/background.md](references/background.md).
