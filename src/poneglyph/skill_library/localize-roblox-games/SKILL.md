---
name: localize-roblox-games
description: "Translate a Roblox game: automatic text capture and translation, localization tables with keys, dynamic texts with parameters, plural, images and names, layouts that survive long words, and checking in Studio. Use for multilingual games, missing translations and text that breaks the interface."
metadata:
  version: "1.0.0"
  tags: "roblox-localization, roblox, translation, languages, localization-table, internationalization"
  requires: "code-reading, code-editing"
  example-task: "Translate my Roblox game into German, Spanish and Portuguese, including texts made by scripts."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Localize Roblox games

The cheapest translation is less text. Pictures, numbers and icons need none and also help younger players. Translate what remains.

## Which languages?

Look in the analytics at the countries and languages of your visitors. English plus the two or three strongest languages reaches most. Spanish, Portuguese (Brazil), French, German, Indonesian and others are often large on Roblox, but your own numbers decide.

## The quick way

1. Creator Dashboard, localization: set the source language and languages.
2. Switch on **automatic text capture**. Roblox collects texts from the interface while people play.
3. Switch on **automatic translation**. It fills only empty entries; manual translations stay.
4. Correct the 50 most visible texts by hand or by people who speak the language: buttons, tutorial, shop.

`GuiObject.AutoLocalize` must be on for text that should be translated, and **off** for player names, pet names and numbers without words. Otherwise such texts land in your table.

Badges, passes and game description have translations of their own in the dashboard. Text inside images is not captured.

## Texts from scripts

Never build sentences by joining pieces, because word order differs between languages. Use keys with named parameters in the localization table:

| Key | Source (en) | de |
| --- | --- | --- |
| `Quest_Collect` | `Collect {count:int} {item}` | `Sammle {count:int} {item}` |
| `Shop_NeedMore` | `You need {amount} more` | `Dir fehlen {amount}` |

```lua
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")

local Text = {}
local translator: Translator? = nil

function Text.load()
	local ok, result = pcall(function()
		return LocalizationService:GetTranslatorForPlayerAsync(Players.LocalPlayer)
	end)
	translator = if ok then result else nil
end

function Text.get(key: string, args: { [string]: any }?, fallback: string): string
	if translator then
		local ok, result = pcall(function()
			return (translator :: Translator):FormatByKey(key, args)
		end)
		if ok then
			return result
		end
	end
	return fallback -- readable source text, never an empty label or the key
end

return Text
```

- Translate on the **client**. The server sends key and parameters, not finished sentences, since each player has a different language.
- Parameters such as item names are translated first by their own key.
- Plural: two keys (`Coin_One`, `Coin_Many`) or a form without plural ("Coins: 5"). Some languages have more than two forms, so prefer the second way.
- If the player changes the language, load the translator again and refresh open windows.

## Layout

- German and Russian texts can be 30 to 40 % longer. Leave space, allow two lines, use a minimum size with `TextScaled` and `UITextSizeConstraint` only carefully.
- Test with artificially long text ("[Šhöþ — — — —]") before the translation exists. Whatever is not in brackets is still hard-coded.
- Check that the font contains the characters (Cyrillic, Thai, Japanese).
- Large numbers: 1.2M is understood almost everywhere; dates and times are better shown as remaining time ("2 h 15 min").

## Quality

Give translators context: where the text stands, who speaks, how long it may be. Keep a list of fixed terms (Rebirth, Gem, Pet), so that the same thing always has the same name. Automatic translations of jokes and short words ("Set", "Lead") are often wrong; read
them in the game, not in the table.

## Test

In Studio set another language through player emulation, and play the first ten minutes: tutorial, shop, error messages, a purchase, end of round. Look for English remains, cut-off words, visible keys and curly brackets.

## Sources

- Roblox Creator Docs: [Localization](https://create.roblox.com/docs/production/localization),
  [Automatic translation](https://create.roblox.com/docs/production/localization/automatic-translations),
  [Localize with scripting](https://create.roblox.com/docs/production/localization/localize-with-scripting),
  [Dynamic content](https://create.roblox.com/docs/production/localization/translate-dynamic-content)
