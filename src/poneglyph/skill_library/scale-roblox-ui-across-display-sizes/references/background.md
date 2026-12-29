# Scale Roblox UI across phone, tablet and desktop: background

## Notes
`AutomaticSize` resizes a GuiObject to its descendants; when it is enabled, the `Size` property acts as the minimum size. `ScrollingFrame` uses `AutomaticCanvasSize` instead.

Studio infers UDim2 input: a single `0.5` becomes scale on both axes, a single `20` becomes 20 pixels offset.

Device Simulator is in beta and simulates screen dimensions, pixel density, on-screen keyboard and platform; Display scaling offers Physical size, Actual resolution and Fit to window. Phone devices are grouped as Flagship, Mid-range and Entry level.

Small screens: move less important buttons into a collapsible menu, and check that the on-screen keyboard does not cover needed controls.

## Result format
Per UI element: Position/Size as Scale or Offset, AnchorPoint, constraints (min/max size, aspect ratio, text size), ScreenInsets of its ScreenGui, and behaviour per DisplaySize category; plus a test list of simulated devices with findings.

## Failure cases
- Window covers the whole phone screen: no MaxSize and Scale near 1 on a small display is fine, but check overlap with default touch controls.
- Text unreadable on phones: TextScaled without UITextSizeConstraint, or MinTextSize below 9.
- Buttons hidden behind the notch or top bar: ScreenGui uses ScreenInsets None.
- Layout ignores cell sizes: a UISizeConstraint or UIAspectRatioConstraint child overrides the UIGridLayout/UIListLayout.

## Sources
- Roblox Creator Docs, Position and size UI objects: https://create.roblox.com/docs/ui/position-and-size
- Roblox Creator Docs, Size modifiers and constraints: https://create.roblox.com/docs/ui/size-modifiers
- Roblox Creator Docs, Cross-platform development: https://create.roblox.com/docs/projects/cross-platform
- Roblox Creator Docs, On-screen UI containers: https://create.roblox.com/docs/ui/on-screen-containers
- Roblox Creator Docs, Device Simulator: https://create.roblox.com/docs/studio/device-simulator
- Roblox Creator Docs, Adaptive design guidelines: https://create.roblox.com/docs/production/publishing/adaptive-design
