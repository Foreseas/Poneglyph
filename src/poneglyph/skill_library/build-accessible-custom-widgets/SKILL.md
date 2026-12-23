---
name: build-accessible-custom-widgets
description: "Use this when building custom interactive components (dropdowns, comboboxes, tabs, menus, dialogs, disclosure) instead of native elements. Covers using native HTML first, WAI-ARIA Authoring Practices patterns, keyboard interaction, roving tabindex, required ARIA states, and testing with screen readers."
metadata:
  version: "1.0.1"
  tags: "accessibility, aria, wai-aria, keyboard-navigation, combobox, a11y, custom-components"
  example-task: "Our custom select is a div with click handlers; keyboard and screen reader users cannot use it. Make it accessible."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Build accessible custom widgets

## Decision table

| Situation | Do |
| --- | --- |
| Native element does the job (button, select, details, dialog) | use it; style it |
| Custom combobox/listbox | follow the APG combobox pattern: role=combobox, aria-expanded, aria-controls, aria-activedescendant, options with aria-selected |
| Tabs | role=tablist/tab/tabpanel, arrow keys move focus (roving tabindex), Tab moves to panel |
| Clickable div | replace with <button>; if impossible, role=button, tabindex=0, Enter and Space handlers |

## Commands and code

```html
<button type="button" aria-haspopup="menu" aria-expanded="false" aria-controls="menu1" id="menubtn">Options</button>
<ul id="menu1" role="menu" aria-labelledby="menubtn" hidden>
  <li role="menuitem" tabindex="-1">Rename</li>
  <li role="menuitem" tabindex="-1">Delete</li>
</ul>
<!-- Escape closes and returns focus to the button; arrows move between items -->
```

## Pitfalls

- No ARIA is better than wrong ARIA: role=menu promises menu keyboard behavior; site navigation is usually not a menu.
- aria-label on a div with no role is often ignored.
- Hidden content must be hidden from assistive tech too (hidden attribute, not just opacity).
- Test with a real screen reader (NVDA + Firefox/Chrome, VoiceOver + Safari); automated tools catch about a third of issues.
