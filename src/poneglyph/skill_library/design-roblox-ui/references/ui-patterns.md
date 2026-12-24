# Roblox UI patterns and pitfalls

## Screen hierarchy recipes

**HUD (always on).** A `ScreenGui` in `StarterGui` with `ResetOnSpawn = false`, then
separate corner containers anchored to screen edges. Put health or ammo near the
relevant interaction area, objective text at the top with the top-bar inset
respected, and currency compact. Keep each cluster far from the mobile control
zones. Hide nonessential HUD clusters while a full-screen shop or inventory is open.

**Modal panel (shop, inventory, dialog).** A dimmed full-screen hit area for outside
clicks, then a panel with `Active = true` so clicks on the panel do not reach the
outside control. Center it with `AnchorPoint = Vector2.new(0.5, 0.5)` and
`Position = UDim2.fromScale(0.5, 0.5)`, cap its size with `UISizeConstraint`, add
`UIPadding`, and use a vertical `UIListLayout` for the body. On close, restore the
previous `GuiService.SelectedObject` on console. Avoid two open modals with
conflicting outside-click controls.

**List row.** Parent `UIListLayout` owns row order; each row uses `LayoutOrder` and a
fixed or min height. A row's image uses `UIAspectRatioConstraint`; text uses
`TextWrapped` plus `AutomaticSize`; trailing action buttons stay a minimum tap size.
For an inventory grid use `UIGridLayout` with `CellSize` and `CellPadding`; the
scrolling parent handles overflow.

**Tab bar.** A horizontal `UIListLayout` with `HorizontalFlex` or `UIFlexItem` can
give each tab an equal share as the tab count changes. Use a clear selected state,
not only color; on console, make the selected tab reachable and announce the current
page through its label.

**In-world prompt.** Use `ProximityPrompt` for approach-and-interact actions, or a
`BillboardGui`/`SurfaceGui` for labels and status attached to an object. Prompt events
are client-triggerable; the server must still validate state and distance. Do not
use in-world UI for information that must be readable at a distance.

## Sizing rules that hold up

- A phone HUD button should be a comfortable touch target, not a 22 px icon. A
  commonly used baseline is 44–48 px minimum in device-independent-ish terms, then
  check it in Roblox's device emulator on a real feel test.
- Scale everything as a unit with `UIScale` when designing a fixed-composition
  screen; do not scale font sizes independently in every label.
- `UISizeConstraint` takes precedence over a layout structure, and
  `UIAspectRatioConstraint` can also override layout-driven sizing. If a grid cell
  collapses or overlaps, check constraints before suspecting the grid.
- `UIListLayout` overrides or influences sibling `Position`, `Rotation`, and `Size`.
  Remove manual offsets when switching to a layout.
- `AutomaticSize` uses the existing `Size` as a minimum. Set the size to zero or a
  small minimum on the axis that should grow. For `ScrollingFrame`, use
  `AutomaticCanvasSize` instead.
- `TextScaled` plus `UITextSizeConstraint` bounds text, but all-caps display text and
  long sentences have very different scaling needs. Use explicit sizes for body copy
  and only scale display text or numbers.
- For localized text, `AutomaticSize` and wrapping let a translation grow the panel;
  test the longest supported locale rather than adding a fixed "max characters"
  assumption.
- Use `GuiService:GetGuiInset()` when a full-screen custom layout needs to account
  for the top bar. A `ScreenGui` with `IgnoreGuiInset = false` (default) already
  respects the inset; if you ignore it for a background, pad the content back in.

## Input, focus, and state

- `Activated` is the cross-platform button event. Use it instead of
  `MouseButton1Click` and `MouseButton1Down` for ordinary actions.
- For a list of selectable items under gamepad navigation, every item needs
  `Selectable = true`; set `GuiService.SelectedObject` to a sensible default when
  the list opens and move it to a neighbor before deleting the focused item.
- A disabled button should be visibly disabled and reject activation in code, not
  just fail silently when clicked. During an in-flight purchase or request, show a
  pending state and ignore duplicate activation.
- `TextBox.FocusLost(enterPressed, inputObject)` fires for both Enter and clicking
  outside. Only submit when `enterPressed` is true; validate emptiness and length.
- `ImageButton` has `HoverImage` and `PressedImage`; `TextButton` changes are manual.
  On touch there is no hover, so pressed/selected/success feedback matters more.
- Status must not rely on color alone: use icon, label, or shape as well. Keep text
  contrast sufficient over gradients and the game world.

## Styling and motion

- `UICorner` with scale rounds as a percentage of the shorter edge (0.5 is a pill);
  offset rounds by pixels. Use offset for consistent card corners across sizes.
- `UIStroke` outlines text or a border depending on its parent. Do not animate its
  `Thickness` on text; the docs warn it can cause flickering and performance cost.
- `UIShadow` supports `Shape` and `Text` modes, `BlurRadius`, `Offset`, `Spread`,
  `Inset`, and `ShowBehindParent`. It follows `UICorner` and nonzero rotation. Use
  `ShowBehindParent = false` if a transparent parent should not darken what is
  behind it.
- `UIGradient` works on the parent or on a stroke/shadow independently; gradients
  are decorative. Do not make text legible only via gradient contrast.
- Roblox's styling API uses `StyleSheet` (rules, tokens, themes, queries),
  `StyleLink` on a `ScreenGui`, and `GuiState` selectors (hover/pressed/etc.).
  Only one `StyleSheet` applies to a given tree. Treat it as an optional design
  system, not a mandatory layer; older experiences may not have it enabled.
- For motion, tween position, size, transparency, or color in short runs. Use
  `TweenInfo` with a deliberate duration and easing. Avoid looping tweens on
  background UI and avoid animating a label's text every frame.

## How the open-source examples use UI

- **Imperium's asset manager** (`AssetManagerUI.client.luau`) uses a central
  `UIManager`/`ControlManager`, returns focus to the selected row when a panel's
  actions close, uses `Activated` for all actionable controls, and keeps the
  selected asset highlighted with a `UIStroke`. It also rebuilds a row only when the
  server's `UpdateAsset` event arrives and removes rows on `RemoveAsset`.
- **Simple Roblox Game's shop** (`ClientShop.lua`) shows a complete flow with a
  close background, `Active` panel, padding, rounded corners, and feedback text.
  It is a teaching implementation: it builds the whole UI in code, uses
  `MouseButton1Click` and `TextScaled` on everything, and has no gamepad focus
  management. Copy the flow, improve the responsiveness and input handling.
- **RENTED's StarterGui** keeps each screen in its own folder with small client
  scripts (loader, night text, settings). That separation mirrors the
  one-screen-family/one-controller idea and works well with Rojo.

## Common mistakes

- Full-screen overlay with no `Active` background, so clicks hit the world or
  buttons underneath.
- A close button inside a layout with no padding or touch target, or two close paths
  that fight over input.
- `TextScaled` on paragraphs; tiny unreadable text on phones and giant text on desktop.
- Position math that assumes one screen aspect ratio or one platform's control layout.
- Hover-only labels or icons that hide information on touch.
- Styling each item separately with slightly different colors and radii; define
  roles and reuse them.
- Building every hidden screen at join and leaving them all enabled or transparent.
- Testing only in Studio's desktop viewport and never in phone/tablet/console
  emulation or a real device.
