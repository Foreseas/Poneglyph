---
name: scale-roblox-ui-across-display-sizes
description: "use this when a Roblox UI looks right on desktop but too small, huge, stretched or cut off on small mobile displays or large TVs (UI skalieren, responsive UI, verschiedene Bildschirmgrößen, Handy UI zu klein) using Scale vs Offset, UISizeConstraint, UIAspectRatioConstraint, UITextSizeConstraint, UIScale, ScreenInsets and Device Simulator."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Position and size page (Scale/Offset, AnchorPoint), Size modifiers page (UIScale, UISizeConstraint, UIAspectRatioConstraint, UITextSizeConstraint, MinTextSize not below 9, constraints override layouts), Cross-platform page (Scale positioning, 4K TV caveat, ViewportDisplaySize categories), Screen insets include, Device Simulator page (beta, categories, physical size mode) were opened and the API names and statements above compared with them. 2026-12-29: LayerCollector.ResetOnSpawn reference checked. Example states that ShopGui must be a direct child of StarterGui with ResetOnSpawn false."
  not-checked: "code was not run in Roblox Studio; sizes in the example are example values; style queries and flex layouts only mentioned"
  resources: "references/background.md"
  tags: "roblox, ui, responsive-design, scaling, screensize, device-simulator, safe-area"
  example-task: "In a Roblox game, make the shop window fill most of a phone screen but stay at most 600 px wide on desktop, keep square item icons, and keep text readable."
---
# Scale Roblox UI across display sizes

## When to use / not
- Building or fixing ScreenGui layouts that must work on phones, tablets, desktop and console.
- Not for SurfaceGui/BillboardGui layout in the 3D world, or pure visual styling (colors, strokes).

## Steps
1. Position with Scale: Scale is a percentage of the container, Offset is pixels. The cross-platform guide recommends Scale for positioning because pixel counts and densities vary across devices; use `AnchorPoint` to choose the origin (e.g. `(1, 0)` with AnchorPoint `(1, 0)` pins to the top-right).
2. Size with Scale plus limits: Scale sizing such as 75% width works on phones and monitors, but the guide warns it renders huge on 4K TVs, so add a `UISizeConstraint` child with `MinSize` and `MaxSize` in pixels.
3. Keep proportions with a `UIAspectRatioConstraint` child (`AspectRatio` is width divided by height; default 1 keeps squares square).
4. Keep text readable: with `TextScaled`, add a `UITextSizeConstraint`; the docs say not to use `MinTextSize` below 9 because text becomes hard to read.
5. Know the override rule: when an object is controlled by both a layout such as `UIListLayout` and a `UISizeConstraint` or `UIAspectRatioConstraint`, the constraint overrides the layout and controls the size.
6. Use `UIScale` to scale an object and its children proportionally (including strokes and corners), e.g. for hover tweens or a global UI size setting.
7. Adapt by display category instead of guessing pixels: read `GuiService.ViewportDisplaySize` (`Enum.DisplaySize.Small` for most tablets/mobiles/handhelds, `Medium` for most laptops and monitors, `Large` for most TVs or larger) and listen with `GetPropertyChangedSignal("ViewportDisplaySize")`. Style queries such as `@ViewportDisplaySizeSmall` can swap tokens without code.
8. Respect safe areas with `ScreenGui.ScreenInsets` (default `CoreUISafeInsets`); use `None` only for non-interactive backgrounds.
9. Test with Device Simulator (beta, enable under File > Beta Features > New Device Simulator): switch phone/tablet/desktop/console, rotate, and use Physical size mode to judge real tap-target and text size.

## Client example (not run in Roblox Studio)
```lua
--!strict
-- LocalScript in StarterPlayerScripts; expects StarterGui.ShopGui.Window (a Frame).
-- ShopGui must be a direct child of StarterGui with ResetOnSpawn = false, otherwise a respawn replaces it and this script keeps the old window.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")

local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
local window = playerGui:WaitForChild("ShopGui"):WaitForChild("Window") :: Frame

local constraint = Instance.new("UISizeConstraint")
constraint.MinSize = Vector2.new(260, 200) -- example values in pixels
constraint.MaxSize = Vector2.new(600, 480)
constraint.Parent = window

local function apply()
	local size = GuiService.ViewportDisplaySize
	if size == Enum.DisplaySize.Small then
		window.Size = UDim2.fromScale(0.92, 0.8) -- example values
	else
		window.Size = UDim2.fromScale(0.5, 0.6)
	end
	window.AnchorPoint = Vector2.new(0.5, 0.5)
	window.Position = UDim2.fromScale(0.5, 0.5)
end

GuiService:GetPropertyChangedSignal("ViewportDisplaySize"):Connect(apply)
apply()
```

## Pitfalls
- Sizing everything in Offset pixels: fine on the monitor where it was built, tiny or overflowing on other devices.
- Pure Scale sizing without `UISizeConstraint`, which becomes oversized on large TVs.
- Square icons stretched because width and height scale independently; add `UIAspectRatioConstraint`.
- Expecting a layout to win over a size or aspect constraint; the constraint overrides the layout.
- Judging phone UI only at monitor size; use Device Simulator's Physical size mode or a real phone.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
