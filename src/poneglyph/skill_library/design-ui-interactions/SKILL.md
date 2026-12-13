---
name: design-ui-interactions
description: Design navigation, dialogs, menus, tooltips, feedback, and UI transitions with clear state changes, predictable dismissal, and appropriate motion.
metadata:
  version: "1.0.1"
  tags: "interaction, frontend, navigation, modal, dropdown, tooltip, motion"
  requires: "code-reading, code-editing"
  example-task: "Make this dialog and dropdown behave consistently with keyboard and pointer input."
  resources: "references/navigation.md, references/feedback.md, references/motion.md, references/transitions.md"
---

# Design UI interactions

Choose the interaction from its purpose. Use navigation for a destination, a dialog
for a bounded task that requires attention, a menu for a choice, and a tooltip for
supplementary explanation. Essential information must remain available without
hover. Prefer the project's established components and native semantics.

Map the relevant states and transitions before styling: how the interaction opens,
what changes while it is open, how it succeeds or fails, and how the user returns.
For overlays, define initial focus, keyboard access, dismissal, and focus return.
Choose focus containment to match the component; a tooltip is different from a
modal dialog. Preserve unsaved work when dismissal could discard it.

Communicate progress and outcomes near the affected control. Keep repeated actions
responsive. Use movement to explain entry, exit, or continuity, and let reduced
motion retain the same meaning through static cues. Make transitions interruptible
where the user can quickly reverse the action.

Verify keyboard and pointer flows, repeated open/close, interruption during motion,
and error recovery. Check that focus and content remain reachable at narrow widths.
Use browser checks when available and state any unverified behavior.

Read [navigation](references/navigation.md) for presentation choices,
[feedback](references/feedback.md) for state communication,
[motion](references/motion.md) for frequency and duration decisions, or
[transitions](references/transitions.md) for element-specific movement.
