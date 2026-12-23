---
name: build-dropdown-validation-lists-in-google-sheets
description: "use this when restricting spreadsheet columns to standardized values with range-backed dropdown menus in Google Sheets. Not for building complex multi-user relational web apps."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, spreadsheets, google-sheets, validation, dropdowns"
  example-task: "Add a standardized Status and Department dropdown backed by a hidden Lookup tab across a 500-row tracker."
---
# Build dropdown validation lists in Google Sheets

## When to use / not
- Free-text entries ('Done', 'done ', 'Completed') are breaking pivot tables, COUNTIF summaries, or filters.
- You need strict database referential integrity or role-based row-level access control.

## Steps
1. Create a dedicated `Lists` tab holding each allowed option set in its own clean column with a header (e.g., `Lists!A2:A20` for Status).
2. Select the target input column range on the main sheet (e.g., `Tracker!D2:D1000`) and open Data -> Data validation -> Add rule.
3. Choose Criteria: 'Dropdown (from a range)' and point it to `=Lists!$A$2:$A$50` so adding new items later automatically updates every dropdown.
4. Under Advanced options, choose 'Reject the input' for strict fields (status, category) and add short custom help text explaining valid choices.
5. Protect the `Lists` tab from accidental edits and audit existing rows for red validation warning triangles to normalize legacy typos.

## Pitfalls
- Typing options manually into 'Dropdown' instead of 'Dropdown (from a range)', making future updates painful across multiple tabs.
- Leaving 'Show a warning' active when strict uniformity is needed, allowing invalid strings to slip past.
- Including trailing spaces in the lookup list, which causes `COUNTIF` and `VLOOKUP` mismatches.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
