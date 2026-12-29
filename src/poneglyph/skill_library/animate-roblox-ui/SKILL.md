---
name: animate-roblox-ui
description: "use this when animating Roblox UI with tweens — moving, resizing, rotating, fading or recoloring GuiObjects with TweenService:Create and TweenInfo, tweening several properties at once, chaining tweens with TweenBase.Completed, fading a whole group with CanvasGroup.GroupTransparency, cancelling tweens with TweenBase:Cancel, checking PlaybackState, and building a typewriter text effect with MaxVisibleGraphemes (UI-Animation, Tween, Übergang, Einblenden, Ausblenden, Menü einblenden, Schreibmaschineneffekt)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): ui/animation (position, size, rotation, transparency and color tweens, CanvasGroup, multi-property tweens, sequences via Completed, easing style default Quad and direction default Out, typewriter with MaxVisibleGraphemes), reference/engine/classes/TweenService (tweenable types, same-property conflict cancels the earlier tween), reference/engine/classes/Tween (configuration cannot be modified), reference/engine/classes/TweenBase (Cancel does not reset properties, Completed fires on finish or Cancel, not on Pause), reference/engine/datatypes/TweenInfo (defaults, repeatCount -1, Bezier/Spring error), reference/engine/classes/CanvasGroup (GroupTransparency, ClipsDescendants always true). 2026-12-29: GuiObject.Rotation reference (rotation around the center, not AnchorPoint) compared with the ui/animation guide; the two disagree and the engine reference is followed. Notice example now uses a generation counter so an older timer cannot hide a newer notice."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; timing and look of the tweens were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, ui, animation, tween, tweenservice, tweeninfo, canvasgroup, typewriter"
  example-task: "Slide a menu in from the left edge, fade a notification in and out with a CanvasGroup, and stop a running tween when the player closes the menu."
---
# Animate Roblox UI

## When to use / not
- Use when a GuiObject should move, grow, rotate, fade or change color smoothly, for example menus sliding in or a health bar changing width.
- Use when tweens interrupt each other, a cancelled tween leaves the UI mid-way, or a sequence of UI animations must run one after another.
- Not for animating character rigs or playing AnimationTracks.
- Not for camera cutscenes or moving 3D parts.
- Never drive gameplay results from a client-side UI tween; the tween is visual only.

## Steps
1. **Create and play:** `TweenService:Create(instance, tweenInfo, goalTable)` returns a `Tween`; start it with `tween:Play()`. `TweenInfo.new(time, easingStyle, easingDirection, repeatCount, reverses, delayTime)` defaults to 1 second, `Enum.EasingStyle.Quad`, `Enum.EasingDirection.Out`, no repeats and no delay. `repeatCount = -1` repeats indefinitely. The constructor raises an error for `EasingStyle.Bezier` or `EasingStyle.Spring`.
2. **Pick targets:** use scale in `UDim2` targets so positions and sizes stay relative to the screen. Set `AnchorPoint` before tweening position. `Rotation` turns the object around its center, not around `AnchorPoint`; for an off-center pivot, rotate a container that holds the offset content, and add a `UIAspectRatioConstraint` when a size tween must keep its aspect ratio.
3. **Fade or recolor:** tween the transparency or color properties of the object type (for example `BackgroundTransparency`, `TextTransparency`, `ImageTransparency`). To fade or tint a whole group, put it in a `CanvasGroup` and tween `GroupTransparency` or `GroupColor3`; a CanvasGroup always clips descendants.
4. **Combine and chain:** one tween can change several properties together. Chain tweens by starting the next one from the previous tween's `Completed` event, and check the passed `PlaybackState` when a cancelled tween must not continue the chain.
5. **Handle conflicts:** several tweens may run on one object, but not on the same property. If two tweens modify the same property, the earlier tween is cancelled and overwritten by the newest one. A tween's configuration cannot be changed after creation; create a new tween for new goals.
6. **Cancel carefully:** `Cancel()` stops playback and resets the tween variables, but the animated properties stay where they are. `Completed` fires when the tween finishes or is stopped with `Cancel()`; `Pause()` does not fire it.
7. **Typewriter text:** reveal text grapheme by grapheme by increasing `TextLabel.MaxVisibleGraphemes` in a loop with `utf8.graphemes`. Rich text tags break in a character-by-character reveal, so strip them first.

## Pitfalls
- Starting a second tween on the same property and losing the first one without noticing.
- Assuming `Cancel()` returns the UI to its original position.
- Treating every `Completed` as a successful finish, including cancellations.
- Tweening offset pixels for a centered target, which lands differently on other screen sizes.
- Revealing rich text character by character and showing broken tags.

```luau
--!strict
-- LocalScript under a ScreenGui: slide a menu in and out from the left edge.
local TweenService = game:GetService("TweenService")

local screenGui = script.Parent :: ScreenGui
local menu = screenGui:WaitForChild("Menu") :: GuiObject
local toggle = screenGui:WaitForChild("Toggle") :: GuiButton

local shownPosition = UDim2.fromScale(0.02, 0.2)
local hiddenPosition = UDim2.fromScale(-0.4, 0.2)
local info = TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

menu.Position = hiddenPosition
local isOpen = false
local activeTween: Tween? = nil

toggle.Activated:Connect(function()
	isOpen = not isOpen
	if activeTween then
		activeTween:Cancel()
	end
	local goal = if isOpen then shownPosition else hiddenPosition
	local tween = TweenService:Create(menu, info, { Position = goal })
	activeTween = tween
	tween:Play()
end)
```

Background, fade example and sources: [references/background.md](references/background.md).
