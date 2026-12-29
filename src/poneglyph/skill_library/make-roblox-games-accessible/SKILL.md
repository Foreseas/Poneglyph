---
name: make-roblox-games-accessible
description: "use this when making a Roblox game easier to use for players with disabilities or different preferences: larger and higher-contrast text, information not conveyed by color or sound alone, separate volume controls, and support for the player settings PreferredTransparency, PreferredTextSize and ReducedMotionEnabled from GuiService, including why TextScaled or UITextSizeConstraint can block preferred text size (Barrierefreiheit, Accessibility, Farbenblindheit, Kontrast, Schriftgröße, reduzierte Bewegung, Reduced Motion, PreferredTextSize)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): production/publishing/accessibility (over 26% of people have some disability, text size, color contrast, over 5% color blindness and symbols alongside colors, sound non-reliance, PreferredTransparency 1 default and 0 opaque, multiply BackgroundTransparency, TransparentBack tag example, PreferredTextSize Medium default to Large/Larger/Largest, UITextSizeConstraint and TextScaled block scaling, AutomaticSize and TextWrapped behavior, GetTextSize and GetTextBoundsAsync honor it, ReducedMotionEnabled, TweenInfo time 0, fade instead of motion with CanvasGroup, volume controls per group), reference/engine/classes/GuiService (PreferredTransparency 0 to 1 default 1, PreferredTextSize values, ReducedMotionEnabled). 2026-12-29: removing the tag now restores the stored original transparency before the stored value is dropped, so re-adding the tag does not multiply it again."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no playtest with accessibility settings"
  resources: "references/background.md"
  tags: "roblox, accessibility, guiservice, preferredtextsize, preferredtransparency, reducedmotionenabled, color-blindness"
  example-task: "Make a menu respect the player's preferred text size, background transparency and reduced motion settings."
---
# Make Roblox games accessible

## When to use / not
- Use when reviewing or building a Roblox UI or gameplay feedback so players with low vision, color blindness, hearing impairment or motion sensitivity can play.
- Use when UI ignores the player's text size, background transparency or reduced motion settings.
- Not for localizing text into other languages.
- Not for general UI layout or scaling across screen sizes, except where it affects accessibility settings.
- Never convey gameplay-critical information by color alone or by sound alone.
- Never assume `TextScaled` text grows with the player's preferred text size.

## Steps
1. **Text size:** small text is hard to read for players with impaired vision; increase small font labels where possible.
2. **Color contrast:** avoid light text on light backgrounds and dark text on dark backgrounds; pick text and background colors with sufficient contrast.
3. **Color non-reliance:** over 5% of people have some form of color blindness. Add symbols, shapes or labels alongside colors so differences stay visible in grayscale.
4. **Sound non-reliance:** players with hearing impairment or muted volume miss events signalled only by sound. Pair sound cues with visual aids.
5. **Preferred transparency:** `GuiService.PreferredTransparency` maps to the Background Transparency setting. `1` (default) means default transparency, `0` means fully opaque. Multiply each element's `BackgroundTransparency` by it. The docs example tags such elements `TransparentBack`, stores each default, updates on add/remove through `CollectionService`, and reconnects on `GetPropertyChangedSignal("PreferredTransparency")`.
6. **Preferred text size:** `GuiService.PreferredTextSize` defaults to `Enum.PreferredTextSize.Medium`; players can choose Large, Larger or Largest. Text limited by `UITextSizeConstraint` will not shrink below `MinTextSize` or grow above `MaxTextSize`. Text with `TextScaled` enabled is not scaled by the setting. `AutomaticSize` elements resize to fit, and `TextWrapped` text wraps within the element's size. `TextService:GetTextSize()` and `GetTextBoundsAsync()` honor the setting.
7. **Reduced motion:** if `GuiService.ReducedMotionEnabled` is true, reduce or remove UI motion. A simple approach sets `TweenInfo` time to `0`. Alternatively, fade with a `CanvasGroup` instead of moving the UI.
8. **Volume controls:** let players change volume for groups such as sound effects, music and speech separately.
9. **Test:** playtest, open the Settings menu, and change Background Transparency, Text Size and Reduce Motion to check the UI reacts.

## Pitfalls
- Using red vs. green alone to show danger or success.
- Putting a `UITextSizeConstraint` max on text that players may want larger.
- Running long sliding animations for players who enabled reduced motion.
- Storing the current transparency instead of the default, so repeated changes compound.

```luau
--!strict
-- LocalScript in StarterPlayerScripts: apply preferred transparency to tagged UI.
local GuiService = game:GetService("GuiService")
local CollectionService = game:GetService("CollectionService")

local TAG = "TransparentBack"
local defaults: { [GuiObject]: number } = {}

local function apply(object: Instance)
	if object:IsA("GuiObject") then
		local default = defaults[object] or object.BackgroundTransparency
		defaults[object] = default
		object.BackgroundTransparency = default * GuiService.PreferredTransparency
	end
end

for _, object in CollectionService:GetTagged(TAG) do
	apply(object)
end
CollectionService:GetInstanceAddedSignal(TAG):Connect(apply)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(function(object: Instance)
	if object:IsA("GuiObject") then
		local default = defaults[object]
		if default then
			object.BackgroundTransparency = default
		end
		defaults[object] = nil
	end
end)
GuiService:GetPropertyChangedSignal("PreferredTransparency"):Connect(function()
	for object, default in defaults do
		object.BackgroundTransparency = default * GuiService.PreferredTransparency
	end
end)
```

Background and sources: [references/background.md](references/background.md).
