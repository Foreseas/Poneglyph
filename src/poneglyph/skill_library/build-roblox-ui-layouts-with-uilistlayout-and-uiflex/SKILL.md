---
name: build-roblox-ui-layouts-with-uilistlayout-and-uiflex
description: "use this when arranging Roblox UI elements in rows or columns with UIListLayout — choosing FillDirection, SortOrder by LayoutOrder or Name, HorizontalAlignment and VerticalAlignment, Padding between items, Wraps to new lines, distributing or filling space with HorizontalFlex and VerticalFlex, aligning items in a line with ItemLineAlignment, and flexing single items with UIFlexItem and FlexMode Grow, Shrink, Fill or Custom (UI-Layout, Liste, Flex-Layout, Anordnung, Abstände, Umbruch, Roblox UI)."
metadata:
  version: "1.0.0"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): ui/list-flex-layouts (layout overrides Position/Rotation/Size, FillDirection, SortOrder, reversed order by negating LayoutOrder, alignment, Wraps, Padding vs UIPadding, flex performance note, grid layout for strict grids, UIFlexItem FlexMode), reference/engine/classes/UIListLayout (flex enabled conditions, HorizontalFlex/VerticalFlex settings, cross-direction behavior, ItemLineAlignment settings, AutomaticSize as flex basis), reference/engine/classes/UIFlexItem (per-object override, Grow/Shrink/Fill/Custom, GrowRatio)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; layout results on different screen sizes were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, ui, layout, uilistlayout, flex, uiflexitem, uigridlayout, responsive"
  example-task: "In a Roblox UI, lay out a vertical menu of buttons with even spacing, and make a tab bar whose tabs share the full width equally even when tabs are added."
---
# Build Roblox UI layouts with UIListLayout and flex

## When to use / not
- Use when sibling UI elements should line up in a row or column and reflow automatically when items are added or removed.
- Use when items should share free space, stretch across a line, or when one item (such as a slider between two labels) should fill the remaining space.
- Not for scaling a whole ScreenGui across phone, tablet and desktop sizes; that is a separate sizing topic.
- Not for visual styling such as colors, corners or strokes.
- Never rely on a sibling's Position or Rotation while a UIListLayout controls it; the layout overrides or influences them.

## Steps
1. **Insert the layout:** parent a `UIListLayout` to the container. It positions sibling `GuiObject`s in rows or columns and adjusts when siblings are added or removed. It overrides or influences the `Position`, `Rotation` and/or `Size` of its siblings, so edits to those properties do not have the normal effect.
2. **Choose direction and order:** `FillDirection` is horizontal or vertical. `SortOrder` sorts by ascending `LayoutOrder` or alphanumerically by `Name`. To reverse a list, negate the `LayoutOrder` values (for example `0, 1, 2, 3` becomes `0, -1, -2, -3`).
3. **Align and space:** `HorizontalAlignment` and `VerticalAlignment` align the siblings to each other and the list inside its container. `Padding` sets the space between items as scale or offset; use `UIPadding` for space around the list. `Wraps` moves items to another line when they exceed the container.
4. **Distribute free space with flex:** for a horizontal list, `HorizontalFlex` distributes extra horizontal space; for a vertical list, `VerticalFlex` does the same vertically. `Fill` resizes siblings to fill the container, while `SpaceAround`, `SpaceBetween` and `SpaceEvenly` keep their size and add spacing. In the cross direction, `Fill` makes siblings fill that direction. A tab bar with equally wide tabs is a typical `Fill` case.
5. **Align within a line:** in a flex layout, `ItemLineAlignment` sets cross-direction alignment per line: `Automatic`, `Start`, `Center`, `End` or `Stretch`. `Stretch` makes uneven tiles fill their line.
6. **Flex single items:** parent a `UIFlexItem` to one item to override the layout's flex for that item. `FlexMode` `Grow` grows but never shrinks below the basis size, `Shrink` shrinks but never grows above it, `Fill` grows and shrinks so the line fills the container, and `Custom` uses `GrowRatio` and `ShrinkRatio`.
7. **Watch the cost:** flex adds a small performance cost, especially when resizing or adding and removing flex items, so enable it only when needed. Flex is enabled when `HorizontalFlex` or `VerticalFlex` is not `None`, `ItemLineAlignment` is not `Automatic`, `Wraps` is true, or a sibling has a `UIFlexItem`. Prefer a `UIGridLayout` when items must align to a strict grid in both directions.

## Pitfalls
- Setting `Position` on a child and wondering why it does not move under a UIListLayout, or expecting `Padding` to add space around the outside of the list.
- Turning on flex for static layouts and paying the extra layout cost, or using flex for a strict two-dimensional grid where a UIGridLayout fits better.
- Growing items with `Grow` in a container smaller than the combined basis size, which can overflow.

```luau
--!strict
-- LocalScript under a ScreenGui: vertical menu plus a tab bar with equal-width tabs.
local screenGui = script.Parent :: ScreenGui

local menu = Instance.new("Frame")
menu.Size = UDim2.fromScale(0.3, 0.6)
menu.Parent = screenGui

local menuLayout = Instance.new("UIListLayout")
menuLayout.FillDirection = Enum.FillDirection.Vertical
menuLayout.SortOrder = Enum.SortOrder.LayoutOrder
menuLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
menuLayout.Padding = UDim.new(0, 8)
menuLayout.Parent = menu

for index, text in { "Play", "Shop", "Settings" } do
	local button = Instance.new("TextButton")
	button.Size = UDim2.new(1, 0, 0, 40)
	button.LayoutOrder = index
	button.Text = text
	button.Parent = menu
end

local tabBar = Instance.new("Frame")
tabBar.Position = UDim2.fromScale(0.35, 0)
tabBar.Size = UDim2.fromScale(0.6, 0.1)
tabBar.Parent = screenGui

local tabLayout = Instance.new("UIListLayout")
tabLayout.FillDirection = Enum.FillDirection.Horizontal
tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
tabLayout.HorizontalFlex = Enum.UIFlexAlignment.Fill
tabLayout.Parent = tabBar

for index, text in { "Items", "Pets", "Quests", "Codes" } do
	local tab = Instance.new("TextButton")
	tab.Size = UDim2.fromScale(0, 1)
	tab.LayoutOrder = index
	tab.Text = text
	tab.Parent = tabBar
end
```

Background, flex details and sources: [references/background.md](references/background.md).
