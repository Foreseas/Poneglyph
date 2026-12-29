---
name: style-roblox-ui-with-stylesheets
description: "use this when a Roblox UI should share one look across many screens or switch themes — building StyleSheet instances for tokens, themes and design rules, deriving sheets with StyleDerive, linking a sheet to a ScreenGui with StyleLink, writing StyleRule selectors (class, .tag, #name, :Hover state, ::UICorner modifier, @query), referencing tokens with $Name, setting rule properties with SetProperties, and resolving conflicts with StyleRule.Priority (UI-Styling, Stylesheet, Design-System, Theme, Dark Mode, StyleRule, Roblox UI)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): ui/styling (rules, tokens and themes as attributes, queries, StyleLink and one sheet per tree, selector kinds, tokens/theme/design sheet code examples with StyleDerive and $ references), reference/engine/classes/StyleRule (Priority, selector and combinator tables, SetProperties/SetProperty), reference/engine/classes/StyleSheet (GetDerives/SetDerives), reference/engine/classes/StyleLink. 2026-12-29: StyleSheet reference says a sheet outside the DataModel cannot be derived or linked. Example parents the sheets under ReplicatedStorage. Token name in the recipe aligned with the example."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; styled results, theme switching and the Style Editor were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, ui, styling, stylesheet, stylerule, stylelink, themes, tokens"
  example-task: "Give all primary buttons in a Roblox game the same colors and fonts from one style sheet, and add a dark theme that can be swapped without editing every button."
---
# Style Roblox UI with style sheets

## When to use / not
- Use when many UI objects should share colors, sizes or fonts, or when a game needs switchable themes such as light and dark.
- Use when styling is inconsistent because every button sets its own properties.
- Not for laying out or scaling UI across screen sizes (layouts, `UIScale`, constraints).
- Not for animating UI transitions.
- Never put gameplay decisions such as purchases or unlocks into UI styling code; the server decides those.

## Steps
1. **Know the pieces:** style rules in a `StyleSheet` apply to instances matching the rule's `Selector`. Tokens are attributes on a token `StyleSheet` and act as variables. Themes are `StyleSheet`s whose attributes map theme names to tokens. Queries apply styles conditionally based on context.
2. **Create tokens:** make a `StyleSheet` (for example `Tokens`) and set attributes such as `tokens:SetAttribute("Gold", Color3.fromHex("FFCC00"))`.
3. **Create themes:** make theme sheets, add a `StyleDerive` child whose `StyleSheet` points to the tokens, and set theme attributes that reference tokens with a `$` prefix, for example `theme:SetAttribute("BackColor", "$Gold")`.
4. **Create the design sheet:** make a `StyleSheet` with a `StyleDerive` pointing to the active theme. To switch themes, point the derive at another theme sheet.
5. **Link it:** add a `StyleLink` under the `ScreenGui` and set `StyleLink.StyleSheet` to the design sheet. The link applies the sheet to the `ScreenGui` and all `GuiObject`s inside it. Only one `StyleSheet` can apply to a given tree.
6. **Add rules:** create `StyleRule` instances under the design sheet and set `Selector`. Selectors: class (`"Frame"`), tag (`".ButtonPrimary"`, a `CollectionService` tag), name (`"#CloseButton"`), state (`":Hover"`), query (`@` prefix, including built-ins such as `@PreferredInputTouch` or `@ReducedMotionEnabledTrue`). Combinators: `>` direct child, `>>` descendant, `,` list, `::` phantom `UIComponent` such as `::UICorner`.
7. **Set properties:** `rule:SetProperties({ BackgroundColor3 = "$BackColor", TextSize = "$Text32" })` or `rule:SetProperty(name, value)`. Values can be literals or `$Token` references.
8. **Apply tags:** tag the UI objects that tag selectors should match, for example `CollectionService:AddTag(button, "ButtonPrimary")`.
9. **Resolve conflicts:** `StyleRule.Priority` decides between rules that set the same property; higher priority wins.
10. **Inspect in Studio:** properties affected by styling are flagged in the Properties window; an overridden value is bold and can be reset to the styled value.

## Pitfalls
- Linking more than one sheet to the same tree; only one applies.
- Writing a token reference without the `$` prefix.
- Expecting a tag selector to match before the tag is added.
- Forgetting `StyleDerive`, so a design sheet cannot see theme or token values.
- Setting properties directly on instances and wondering why the rule seems ignored; direct overrides win for that instance.

```luau
--!strict
-- LocalScript under a ScreenGui: tag-styled primary buttons from tokens and a theme.
local CollectionService = game:GetService("CollectionService")
local screenGui = script.Parent :: ScreenGui

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local sheetFolder = Instance.new("Folder")
sheetFolder.Name = "StyleSheets"; sheetFolder.Parent = ReplicatedStorage
local tokens = Instance.new("StyleSheet"); tokens.Parent = sheetFolder
tokens:SetAttribute("Gold", Color3.fromHex("FFCC00"))
tokens:SetAttribute("Text32", 32)

local theme = Instance.new("StyleSheet"); theme.Parent = sheetFolder
local tokenDerive = Instance.new("StyleDerive")
tokenDerive.StyleSheet = tokens; tokenDerive.Parent = theme
theme:SetAttribute("BackColor", "$Gold")

local design = Instance.new("StyleSheet"); design.Parent = sheetFolder
local themeDerive = Instance.new("StyleDerive")
themeDerive.StyleSheet = theme
themeDerive.Parent = design

local link = Instance.new("StyleLink")
link.StyleSheet = design
link.Parent = screenGui

local rule = Instance.new("StyleRule")
rule.Selector = ".ButtonPrimary"
rule.Parent = design
rule:SetProperties({ BackgroundColor3 = "$BackColor", TextSize = "$Text32", BorderSizePixel = 0 })

local button = Instance.new("TextButton")
button.Size = UDim2.fromOffset(200, 44)
button.Text = "Menu"
button.Parent = screenGui
CollectionService:AddTag(button, "ButtonPrimary")
```

Background, selector tables and sources: [references/background.md](references/background.md).
