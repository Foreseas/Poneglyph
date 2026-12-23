---
name: create-a-master-slide-template-in-powerpoint-and-libreoffice
description: "use this when building a reusable slide master template with consistent fonts, color palette, placeholders, and footers in PowerPoint or LibreOffice Impress. Not for designing custom brand identity systems from scratch."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, presentations, powerpoint, libreoffice, templates"
  example-task: "Build a 16:9 widescreen slide master with title, two-column, and section-divider layouts for recurring quarterly decks."
---
# Create a master slide template in PowerPoint and LibreOffice

## When to use / not
- You or a team repeatedly fix misaligned titles, mismatched fonts, and drifting logos across presentation decks.
- You are creating a one-off visual poster or graphic better built in vector design software.

## Steps
1. Set the slide aspect ratio first (16:9 widescreen) before designing anything so shapes and placeholders do not stretch later.
2. Open View -> Slide Master (PowerPoint) or View -> Master Slide (LibreOffice Impress) and set the theme color palette and heading/body font pair on the master.
3. Place persistent chrome (subtle logo, slide number, footer placeholder) on the master—never paste logos onto individual content slides.
4. Define your slide layouts according to the app's model: in PowerPoint, build 4–6 child layouts under the top parent Slide Master using real Placeholders (Title, Section, Single Content, Two-Column, Image + Caption); in LibreOffice Impress, configure dedicated Master Slides (e.g., Title vs. Content) paired with Impress's built-in slide layouts.
5. Save as a template file (`.potx` or `.otp`), open a fresh deck from it, test Reset Slide / Paste-Keep-Text-Only, and check reading order in an exported PDF.

## Pitfalls
- Using plain text boxes instead of Layout Placeholders on master slides, which prevents users from editing text cleanly or using Outline View.
- Choosing exotic local fonts that substitute unpredictably on another computer instead of widely available sans-serif fonts or embedded open-license fonts.
- Overloading the master with heavy dark backgrounds or giant logos that shrink usable content space.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
