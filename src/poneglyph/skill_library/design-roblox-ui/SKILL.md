---
name: design-roblox-ui
description: Design and implement Roblox GUIs such as HUDs, menus, shops, inventories, and in-world prompts that work on phone, tablet, desktop, and console. Use when building or polishing a Roblox ScreenGui, game HUD, shop, inventory, or other game interface.
metadata:
  version: "1.0.0"
  tags: "roblox-ui, ui, gui, ux, hud, mobile, game-interface"
  requires: "code-reading, code-editing"
  example-task: "Design a mobile-friendly Roblox inventory screen and in-game HUD."
  resources: "references/ui-patterns.md, references/sources.md"
---

# Design Roblox UI

Good Roblox UI is part of play, not a web page pasted over a 3D scene. Decide what the
player is doing when each element is visible, how much attention it deserves, and
which input they are using. Keep essential HUD information glanceable; move browsing,
comparing, and confirming into focused panels or menus.

## Start from context

Separate always-needed status (health, ammo, objective, currency) from contextual
actions (open, interact, revive, claim) and focused screens (shop, inventory,
settings). Show actions near the object or only while relevant; a ProximityPrompt or
in-world control is better than a permanent button for every door and chest.

On touch devices, default controls reserve the bottom-left and bottom-right corners.
Avoid placing important information or custom actions there. Put frequently used
custom buttons within thumb reach relative to the jump/thumbstick controls, not at
fixed offsets that only work on one phone. Remember tablets have different reach than
phones. On all platforms respect the top bar inset and the edge of the screen.

## Build a resizable hierarchy

Compose screens from containers that survive different aspect ratios and text sizes:

- Use scale for the overall placement and proportion of panels; use offset for
  readable text, icons, and a minimum tap target. `UDim2` adds scale and offset.
- Set `AnchorPoint` deliberately when centering or attaching to an edge. Use
  `UIScale` to scale a designed subtree as a unit, `UIAspectRatioConstraint` for
  fixed-shape art or slots, and `UISizeConstraint` to set minimum and maximum sizes.
- Let `UIListLayout`, `UIGridLayout`, `UIPageLayout`, and `UIPadding` own spacing and
  flow instead of hand-positioning every child. Set `LayoutOrder` explicitly; do not
  fight a layout by assigning sibling `Position`/`Size` and expecting it to win.
- Use `AutomaticSize` on text-bearing containers when content length varies, especially
  for localization. Pair with `TextWrapped` and a sensible width. Set a minimum body
  text size with `UITextSizeConstraint` and do not go below about 9 px; prefer larger.
  Avoid `TextScaled` on long body text; it becomes tiny on phones and huge on wide
  panels.
- Use `ScrollingFrame` for lists that can grow; set `AutomaticCanvasSize` and an
  explicit `ScrollBarThickness`. Reuse row instances for long lists rather than
  rebuilding every row on each update.
- Keep one `ScreenGui` per screen family with `ResetOnSpawn = false` when it must
  survive respawns; otherwise intended reset behavior is fine. Use `Enabled` on the
  ScreenGui to hide a whole screen, `Visible` for individual `GuiObject`s, and
  `DisplayOrder`/parent order to settle overlay stacking.

## Make input and states obvious

Connect `GuiButton.Activated` for normal activation; it covers mouse, touch, and
gamepad. `SecondaryActivated` covers secondary input such as right-click or long
press. `MouseButton1Click` only covers one input style. Use the button's hit area
generously and prevent clicks leaking to the world or to a background close control.

Design default, hover, pressed, disabled, loading, success, and error states where
they apply. Image buttons can swap `Image`, `HoverImage`, and `PressedImage`. On
console, set `Selectable` and manage `GuiService.SelectedObject` when opening,
closing, or removing items, so focus does not fall into the world or disappear. Hover
is supplementary: touch has no hover, so essential labels and values must be visible
without it.

For `TextBox`, use `PlaceholderText` for the expected input and handle `FocusLost`:
its `enterPressed` argument distinguishes submitting from clicking away. Sanitize
input on the server as well; client-side filtering is only help for the player.

## Give it a visual direction

Use a small set of decisions across the game: typography scale, color roles, corner
radius, border/stroke weight, spacing steps, and elevation. Ensure text and icon
contrast against every background they can appear over, including the 3D world. Use
transparent backplates or strokes when legibility depends on what is behind the UI.

Roblox modifiers such as `UICorner`, `UIStroke`, `UIGradient`, and `UIShadow` are
enough for most game UI. `UIShadow` can follow a shape or text and supports blur,
spread, offset, and inset; use it to separate layers, not on every object. For a
shared design system, Roblox's `StyleSheet`/`StyleLink`, style tokens, themes, and
style queries provide engine-level styling similar to CSS variables and media
queries. Adopt them when the project already uses them or the team can maintain
them; otherwise a small shared tokens/config module is simpler.

Keep motion purposeful and brief: open/close, state change, reward, and error feedback.
Avoid looping motion behind reading, rapid flashing, and animation on every hover.
Keep the same information available when motion is reduced or disabled.

## Keep it fast

UI runs on the client and competes with rendering and gameplay scripts. Prefer a few
images and shared sprites (with `ImageRectOffset`/`ImageRectSize`) over many unique
textures. Do not rebuild layout or clone screens every frame; update labels when
their values change. Avoid stacking many partially transparent full-screen layers.
Do not tween `UIStroke.Thickness` on text; the engine can re-render many glyph sizes.
Measure on a low-end device, not just in Studio's device emulator.

## Verify

Inspect the screen at narrow phone, tablet, desktop, and wide aspect ratios, in
portrait and landscape where supported. Use long and localized strings, the highest
and lowest text sizes, and empty/loading/error states. Test touch, mouse, keyboard
focus, and gamepad navigation where supported. Confirm the HUD does not cover the
default controls, that closing an overlay returns focus and does not leave the player
in a dead input state, and that no screen duplicates after respawn.

Read [UI patterns](references/ui-patterns.md) for hierarchy recipes, Roblox-specific
pitfalls, and how the open-source games apply these ideas. Read
[sources](references/sources.md) for the documentation behind them.
