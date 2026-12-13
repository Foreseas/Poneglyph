---
name: design-websites
description: Design and build websites, landing pages, product pages, and storefronts with clear hierarchy and a visual direction grounded in the product and available references.
metadata:
  version: "1.0.1"
  tags: "website, frontend, design, landing, storefront"
  requires: "code-reading, code-editing"
  example-task: "Build a polished website for a furniture shop."
  resources: "references/screen-design.md, references/visual-discipline.md, references/interface-purpose.md"
---

# Design websites

Start from the requested page, its real content, and the visitor's main action.
In an existing product, inspect its components, typography, colors, and navigation
before deciding what to change. Keep the user's chosen style and scope.

For a new visual direction, use supplied references or inspect relevant examples
when browsing is available and useful. Extract hierarchy, density, image placement,
and action placement. Give the page its own composition and content. If references
are unavailable, choose a direction from the brief and proceed.

Turn the direction into a small set of reusable choices: type hierarchy, content
width, spacing rhythm, surfaces, accent usage, and image treatment. Let the content
determine sections and component shapes. Repeated cards, gradients, and decorative
badges should serve a purpose; adding them everywhere weakens emphasis.

Build a complete primary flow early. Use realistic headings and content lengths,
meaningful controls, and images that support the page. Preserve the information
hierarchy when the page stacks at narrow widths. Add the loading, empty, and error
states required by actual interactions.

Inspect the rendered result when a browser is available. Check the first viewport,
the full page, a narrow viewport, and the main action. Fix hierarchy and composition
before small decoration. Explain any functionality or visual verification that
could not be completed.

For deeper decisions, read [screen design](references/screen-design.md) when choosing
references, [visual discipline](references/visual-discipline.md) when the page feels
generic, and [interface purpose](references/interface-purpose.md) when deciding
which elements belong. These references are optional; the method above stands alone.
