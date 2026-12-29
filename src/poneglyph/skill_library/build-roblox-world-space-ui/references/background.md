# Build Roblox world-space UI — Background

## Containers
- `SurfaceGui`: renders UI objects on a part's surface and allows basic user interaction. Children face the same direction as the surface chosen by `Face`.
- `BillboardGui`: container whose children always face the camera. Useful for health meters or names above characters and for markers.

## SurfaceGui details
- Parent to the part and set `Face`, or store the SurfaceGui in `StarterGui` and set `Adornee` to any `BasePart`. `Adornee` overrides the direct parent and can be set from a script at runtime.
- Interactive elements receive input only when the SurfaceGui is in the player's `PlayerGui` (typically via `StarterGui`), and the part's `CanQuery` must be true.
- The canvas occupies the entire face; use scale for child size and position, and `UIAspectRatioConstraint` to keep proportions.
- `ZOffset` layers multiple SurfaceGuis on the same face without lifting the container off the surface.
- `MaxDistance`: default 1000; 0 means no limit.

## BillboardGui details
- Parent to a `BasePart` or `Attachment`, or store in `StarterGui` and set `Adornee`.
- Interactive elements receive input only when the BillboardGui is in the player's `PlayerGui`.
- Scale components of `Size` are stud sizes in 3D space, for example `UDim2.fromScale(10, 2)` gives a 10:2 billboard that changes apparent size with camera distance.
- `StudsOffset` shifts the canvas on X (left/right), Y (up/down) and Z (forward/back) relative to the camera.
- `TextScaled` helps labels scale with a size-scaled billboard.
- `MaxDistance`: 0 or inf (default) means no limit.

## Occlusion and light (both containers)
- `AlwaysOnTop` false (default): rendered like other 3D content and occluded by it. True: always rendered over 3D content and not influenced by lighting.
- `Brightness`: factor for emitted light, range 0 to 1000.
- `LightInfluence`: 0 to 1; 1 means surrounding lighting fully controls the appearance, 0 means no effect.
- `Brightness` is inaccessible in Studio and has no effect when `LightInfluence` is 1 or `AlwaysOnTop` is true.

## SurfaceGui screen example (`--!strict`)
```luau
--!strict
-- LocalScript in StarterGui: clickable screen on a wall part, SurfaceGui lives in PlayerGui.
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui") :: PlayerGui
local screenPart = Workspace:WaitForChild("ShopScreen") :: BasePart
screenPart.CanQuery = true

local surface = Instance.new("SurfaceGui")
surface.Name = "ShopScreenGui"
surface.Adornee = screenPart
surface.Face = Enum.NormalId.Front
surface.MaxDistance = 80
surface.Parent = playerGui

local button = Instance.new("TextButton")
button.Size = UDim2.fromScale(0.6, 0.3)
button.Position = UDim2.fromScale(0.2, 0.35)
button.Text = "Open shop"
button.Parent = surface

local aspect = Instance.new("UIAspectRatioConstraint")
aspect.AspectRatio = 3
aspect.Parent = button

button.Activated:Connect(function()
	print("Shop button pressed locally")
end)
```

## Sources
- https://create.roblox.com/docs/ui/in-experience-containers
- https://create.roblox.com/docs/reference/engine/classes/SurfaceGui
- https://create.roblox.com/docs/reference/engine/classes/BillboardGui
