# Make Roblox games accessible — Background

## Why
Accessibility is the practice of designing products and services usable by people with disabilities. The guidelines cite that over 26% of people have some type of disability.

## Player preferences
| Setting | Property | Values |
| --- | --- | --- |
| Background Transparency | `GuiService.PreferredTransparency` | 0 to 1; 1 default, 0 fully opaque |
| Text Size | `GuiService.PreferredTextSize` | Medium (default), Large, Larger, Largest |
| Reduce Motion | `GuiService.ReducedMotionEnabled` | true if the player wants motion reduced or removed |

Use `GetPropertyChangedSignal` to react when a player changes a setting during play.

## Reduced motion example (`--!strict`)
```luau
--!strict
-- LocalScript: slide a menu in, or fade it in when reduced motion is enabled.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
local menuUI = playerGui:WaitForChild("MenuUI")
local settingsFrame = menuUI:WaitForChild("SettingsFrame") :: GuiObject

local canvasGroup = Instance.new("CanvasGroup")
canvasGroup.Size = UDim2.fromScale(1, 1)
canvasGroup.BackgroundTransparency = 1
canvasGroup.Parent = menuUI
settingsFrame.Parent = canvasGroup

local tweenInfo = TweenInfo.new(0.75, Enum.EasingStyle.Cubic, Enum.EasingDirection.Out)
local tween: Tween
if GuiService.ReducedMotionEnabled then
	canvasGroup.GroupTransparency = 1
	tween = TweenService:Create(canvasGroup, tweenInfo, { GroupTransparency = 0 })
else
	canvasGroup.Position = UDim2.fromScale(0, -1)
	tween = TweenService:Create(canvasGroup, tweenInfo, { Position = UDim2.fromScale(0, 0) })
end
tween:Play()
```

## Sources
- https://create.roblox.com/docs/production/publishing/accessibility
- https://create.roblox.com/docs/reference/engine/classes/GuiService
