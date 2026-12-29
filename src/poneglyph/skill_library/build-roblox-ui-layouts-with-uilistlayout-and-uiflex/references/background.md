# Build Roblox UI layouts with UIListLayout and flex — Background

## How UIListLayout works
`UIListLayout` positions sibling `GuiObject`s into horizontal rows or vertical columns inside their parent and adjusts when siblings are added or removed, or when a sibling's `Name` or `LayoutOrder` changes. The `Position` and `Rotation` of each sibling are ignored or overridden; each sibling keeps its `Size` unless flex is used.

## Direction, order, alignment, spacing
- `FillDirection`: horizontal or vertical.
- `SortOrder`: ascending numeric `LayoutOrder`, or alphanumeric `Name`. Reverse order by negating `LayoutOrder` values.
- `HorizontalAlignment` / `VerticalAlignment`: align siblings to each other and the list bounds inside the container. This differs from `ItemLineAlignment`, which aligns items within a line without moving the list bounds.
- `Padding`: space between items, scale or offset. It does not pad around the list; use `UIPadding` for that.
- `Wraps`: wrap to another line when default sizes exceed the container.

## Flex
Flex distributes extra space or stretches items. `HorizontalFlex` acts along a horizontal fill direction, `VerticalFlex` along a vertical one.

| Setting | Behavior along the fill direction |
| --- | --- |
| None | Siblings keep their defined size. |
| Fill | Siblings resize to fill the container; the number of siblings per line stays the same. |
| SpaceAround | Equal spacing on both sides of each sibling. |
| SpaceBetween | Equal spacing between siblings, none around them. |
| SpaceEvenly | Equal spacing between and around siblings. |

Cross direction: in a vertical list, `HorizontalFlex = Fill` makes siblings fill the horizontal space; in a horizontal list, `VerticalFlex = Fill` makes them fill the vertical space.

`AutomaticSize` on a child in the fill direction acts as an automatic flex basis; in the cross direction it acts as an automatic cross size (minimum size for the content).

`ItemLineAlignment`: `Automatic` (follows the layout alignment), `Start`, `Center`, `End`, `Stretch`.

Flex is enabled when `HorizontalFlex` or `VerticalFlex` is not `None`, `ItemLineAlignment` is not `Automatic`, `Wraps` is true, or any sibling `GuiObject` has a `UIFlexItem`. Flex costs a little more than a plain list, especially on resize or when flex items are added or removed. A grid layout is preferable when items must align strictly in both X and Y, because grid cells have a consistent size.

## UIFlexItem
A `UIFlexItem` defines flex behavior for its parent `GuiObject` and overrides the controlling `UIListLayout`.
- `Grow`: effective 1:0 grow-shrink ratio; never shrinks below its basis size, so overflow is possible.
- `Shrink`: effective 0:1 ratio when the container is smaller and the layout does not wrap; never grows above its basis size.
- `Fill`: effective 1:1 ratio; the line always fills the container.
- `Custom`: enables `GrowRatio` and `ShrinkRatio` relative to other flex items.

## Slider row example (`--!strict`)
```luau
--!strict
-- LocalScript under a ScreenGui: label, flexible slider, label in one row.
local screenGui = script.Parent :: ScreenGui

local row = Instance.new("Frame")
row.Size = UDim2.fromScale(0.5, 0.08)
row.Parent = screenGui

local layout = Instance.new("UIListLayout")
layout.FillDirection = Enum.FillDirection.Horizontal
layout.SortOrder = Enum.SortOrder.LayoutOrder
layout.VerticalAlignment = Enum.VerticalAlignment.Center
layout.Padding = UDim.new(0, 6)
layout.Parent = row

local function makeLabel(text: string, order: number): TextLabel
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromOffset(60, 24)
	label.LayoutOrder = order
	label.Text = text
	label.Parent = row
	return label
end

makeLabel("Low", 1)

local slider = Instance.new("Frame")
slider.Size = UDim2.fromOffset(40, 12)
slider.LayoutOrder = 2
slider.Parent = row

local flex = Instance.new("UIFlexItem")
flex.FlexMode = Enum.UIFlexMode.Fill
flex.Parent = slider

makeLabel("High", 3)
```

## Sources
- https://create.roblox.com/docs/ui/list-flex-layouts
- https://create.roblox.com/docs/reference/engine/classes/UIListLayout
- https://create.roblox.com/docs/reference/engine/classes/UIFlexItem
