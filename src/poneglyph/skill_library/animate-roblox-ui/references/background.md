# Animate Roblox UI — Background

## Tween basics
Tweening generates intermediate values between two states. `TweenService:Create()` builds a `Tween` from `TweenInfo` and a goal table. Tweenable property types include number, boolean, CFrame, Rect, Color3, UDim, UDim2, Vector2, Vector2int16, Vector3 and EnumItem. `Instance.new()` cannot create a Tween.

`TweenInfo.new(time?, easingStyle?, easingDirection?, repeatCount?, reverses?, delayTime?)`:
- `time` default 1 second; `delayTime` default 0.
- `easingStyle` default `Quad`; `easingDirection` default `Out`.
- `repeatCount` default 0; `-1` repeats indefinitely. `reverses` default false.
- Raises an error if `easingStyle` is `Bezier` or `Spring`.

Easing styles: Linear, Sine, Quad, Cubic, Quart, Quint, Exponential, Circular, Back (overshoots then settles), Bounce, Elastic. Linear ignores the easing direction.

## Property targets
- Position: set `AnchorPoint`, target scale coordinates.
- Size: scale coordinates; `UIAspectRatioConstraint` keeps the aspect ratio.
- Rotation: `GuiObject.Rotation` rotates around the center of the object, not around `AnchorPoint`, so `AnchorPoint` cannot move the pivot (engine reference `GuiObject.Rotation`). The animation guide says to set `AnchorPoint` "to rotate around"; the two pages disagree. Follow the stricter engine reference: for an off-center pivot, rotate a container whose child is offset.
- Transparency: `BackgroundTransparency` for frames; text objects add `TextTransparency` and `TextStrokeTransparency`; image objects add `ImageTransparency`. `UIStroke.Transparency` is the modern stroke option.
- Color: `BackgroundColor3`, `BorderColor3`, `TextColor3`, `ImageColor3`; `UIStroke.Color` for strokes.
- Group: a `CanvasGroup` applies `GroupTransparency` and `GroupColor3` to its flattened descendants and always clips them. Descendants render as a flattened texture only when the ancestor LayerCollector uses `ZIndexBehavior.Sibling`.

## Conflicts, cancellation, completion
- Multiple tweens can run on the same object, but not on the same property; the earlier tween is cancelled and overwritten by the most recent one.
- A tween's configuration can be read but not modified; create a new tween for new goals.
- `Cancel()` halts playback and resets tween variables, not the animated properties. After `Cancel()`, playing again takes the full duration.
- `Completed(playbackState)` fires when the tween finishes or is stopped with `Cancel()`. `Pause()` does not fire `Completed`.

Style transitions in `StyleRule` definitions are another way to animate UI properties; see the Style Editor guide.

## Fade a notification with CanvasGroup (`--!strict`)
```luau
--!strict
-- LocalScript under a ScreenGui containing a CanvasGroup named Notice.
local TweenService = game:GetService("TweenService")

local screenGui = script.Parent :: ScreenGui
local notice = screenGui:WaitForChild("Notice") :: CanvasGroup

local fadeIn = TweenInfo.new(0.25)
local fadeOut = TweenInfo.new(0.4)

local generation = 0
local activeOut: Tween? = nil

local function showNotice(seconds: number)
	generation += 1
	local mine = generation
	if activeOut then
		activeOut:Cancel()
		activeOut = nil
	end
	notice.Visible = true
	notice.GroupTransparency = 1
	TweenService:Create(notice, fadeIn, { GroupTransparency = 0 }):Play()
	task.wait(seconds)
	if mine ~= generation then
		return -- a newer call took over while this one was waiting
	end
	local out = TweenService:Create(notice, fadeOut, { GroupTransparency = 1 })
	activeOut = out
	out.Completed:Connect(function(playbackState: Enum.PlaybackState)
		if mine == generation and playbackState == Enum.PlaybackState.Completed then
			notice.Visible = false
		end
	end)
	out:Play()
end

showNotice(3)
```

## Typewriter outline
Set the label text, then loop over `utf8.graphemes(text)` and set `MaxVisibleGraphemes` to the running index, waiting briefly between steps. Remove rich text tags before animating, and convert `<br />` to line breaks.

## Sources
- https://create.roblox.com/docs/ui/animation
- https://create.roblox.com/docs/reference/engine/classes/TweenService
- https://create.roblox.com/docs/reference/engine/classes/Tween
- https://create.roblox.com/docs/reference/engine/classes/TweenBase
- https://create.roblox.com/docs/reference/engine/datatypes/TweenInfo
- https://create.roblox.com/docs/reference/engine/classes/CanvasGroup
