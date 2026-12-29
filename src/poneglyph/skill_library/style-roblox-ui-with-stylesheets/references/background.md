# Style Roblox UI with style sheets — Background

## Concepts
- **Rules:** part of a `StyleSheet`; apply to every instance matching `StyleRule.Selector`.
- **Tokens:** attributes of a token `StyleSheet`; UI property variables, for example a common color.
- **Themes:** attributes of a theme `StyleSheet`; sets of tokens that can be swapped, for example light and dark.
- **Queries:** conditional styles based on context, comparable to CSS container and media queries.

## Propagation
A `StyleLink` links a `StyleSheet` and its rules to a parent `ScreenGui` and all `GuiObject`s within it. Only one `StyleSheet` can apply to a given tree.

`StyleDerive`, parented to a `StyleSheet`, references another `StyleSheet` from which the parent inherits rules and token definitions. Multiple derives can exist and are ordered by `Priority`. The docs examples derive themes from tokens and a design sheet from a theme, and reference tokens with a `$` prefix in attribute values and rule properties.

## Selectors
| Selector | Meaning | Example |
| --- | --- | --- |
| `[class]` | `GuiObject` or `UIComponent` class | `"Frame"`, `"UICorner"` |
| `.[tag]` | `CollectionService` tag | `".ButtonPrimary"` |
| `#[name]` | `Instance.Name` | `"#CloseButton"` |
| `:[state]` | current `GuiState` | `":Hover"` |
| `@[StyleQuery name]` | child `StyleQuery` with `IsActive` true; built-ins include `@ReducedMotionEnabledTrue`, `@PreferredInputGamepad`, `@PreferredInputTouch` | |

| Combinator | Meaning | Example |
| --- | --- | --- |
| `>` | direct children | `"Frame > .Inventory"` |
| `>>` | descendants | `"ImageButton >> .BlueOnHover"` |
| `,` | list of selectors | `"Frame.TagA, TextLabel.TagA"` |
| `::` | phantom `UIComponent` under matches | `"::UICorner"` |

Example combined selector: `".Container > ImageLabel.BlueOnHover:Hover"`.

## Priority and overrides
`StyleRule.Priority`: higher values take precedence over lower ones for the same property. `StyleBase:InsertStyleRule(rule, priority?)` inserts a rule.

In the Properties window, styled properties are flagged; the displayed value can be the default while the actual value is the styled one. A property modified for a specific object is bold, marking an override. Right-click > **Reset to Default** reverts to the styled value, or the default if not styled.

## Theme switch sketch (`--!strict`)
```luau
--!strict
-- Swap the theme a design sheet derives from.
local function useTheme(themeDerive: StyleDerive, theme: StyleSheet)
	themeDerive.StyleSheet = theme
end

return useTheme
```

## Sources
- https://create.roblox.com/docs/ui/styling
- https://create.roblox.com/docs/ui/styling/editor
- https://create.roblox.com/docs/reference/engine/classes/StyleRule
- https://create.roblox.com/docs/reference/engine/classes/StyleSheet
- https://create.roblox.com/docs/reference/engine/classes/StyleLink
- https://create.roblox.com/docs/reference/engine/classes/StyleDerive
