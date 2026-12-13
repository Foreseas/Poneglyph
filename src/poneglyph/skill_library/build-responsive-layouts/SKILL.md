---
name: build-responsive-layouts
description: Build responsive website and application layouts that preserve content hierarchy across narrow screens, large text, long labels, and changing content.
metadata:
  version: "1.0.1"
  tags: "responsive, frontend, website, layout, accessibility"
  requires: "code-reading, code-editing"
  example-task: "Make this website work on mobile without clipping navigation or cards."
  resources: "references/adaptive-layout.md"
---

# Build responsive layouts

Identify the content that must remain visible and the action that must remain
reachable. Inspect existing layout constraints before adding breakpoints.

Use available space to drive layout changes. Let content wrap and containers grow;
avoid fixed heights around variable text. Use grid or flex layouts with deliberate
minimum sizes, flexible tracks, and sensible content widths. Give images a stable
aspect ratio where possible to prevent shifts while they load.

Choose a breakpoint when the content stops fitting comfortably. Decide explicitly
which columns stack, which navigation adapts, and which secondary content can move.
Keep reading and keyboard order meaningful after those changes. A smaller viewport
should preserve the primary flow.

Check narrow and wide widths, long titles, empty data, and enlarged text. Inspect
horizontal overflow at its source; hiding overflow on the page can conceal clipped
content. Verify that fixed headers, sticky actions, and overlays leave focused
controls reachable. Account for safe insets and right-to-left text when relevant.

Finish when content remains readable, controls remain reachable, and the page has
no unintended clipping or horizontal scrolling across the supported conditions.
If rendering cannot be tested, report that limit.

Read [adaptive layout](references/adaptive-layout.md) for the constraint model and
failure cases when a layout still breaks under changing content.
