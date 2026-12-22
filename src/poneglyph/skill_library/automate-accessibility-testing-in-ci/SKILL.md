---
name: automate-accessibility-testing-in-ci
description: "use this when integrating automated WCAG 2.1/2.2 A & AA accessibility checks into web CI pipelines (Playwright + `@axe-core/playwright`, Pa11y CI, Lighthouse CI, eslint-plugin-jsx-a11y): covering authenticated and interactive UI states, failing PRs on critical/serious regressions without blocking on noisy false positives, and pairing automation with a lightweight manual keyboard/screen-reader gate. Not for Office/PDF accessibility."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "testing, accessibility, wcag, ci, frontend, quality"
  example-task: "Add `@axe-core/playwright` accessibility checks to an existing Playwright E2E suite in GitHub Actions to catch WCAG 2.2 AA regressions on login, checkout and modal states."
---
# Automate accessibility testing in CI

## When to use / not
- Use for automating repeatable web accessibility regression checks in CI alongside targeted manual checks.
- Not for making Word/PowerPoint/PDF files accessible (see make-office-documents-accessible / generate-accessible-pdf-documents) or building custom ARIA widgets from scratch (see build-accessible-custom-widgets).

## Steps
1. **Know what automation catches (only a subset of WCAG issues)**: automated tools reliably catch missing alt text, low color contrast, unlabeled form inputs, duplicate IDs, broken ARIA roles and missing document language/landmarks — they CANNOT prove logical keyboard flow, meaningful alt text or usable screen-reader announcements.
2. **Layer fast static checks + rendered browser checks**: add `eslint-plugin-jsx-a11y` (or framework linter) for instant editor feedback, then run `@axe-core/playwright` (or `pa11y-ci`) against real rendered pages in CI.
3. **Test interactive and authenticated states, not just the landing page**: run axe scans AFTER opening modals, expanding dropdowns, triggering form validation errors and logging into key user flows — broken ARIA states usually hide inside dynamic UI.
4. **Scope rules and severity cleanly**: target explicit WCAG tags (`['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']` where supported); fail CI immediately on `critical` and `serious` violations, and baseline legacy violations with tracked tickets rather than disabling the gate entirely.
5. **Attach redacted, readable violation reports in CI artifacts**: output rule ID, impact, failing CSS selector, sanitized HTML snippet (redact tokens, PII and authenticated session content before uploading artifacts) and Deque help URL.
6. **Add automated keyboard-focus assertions in E2E tests**: assert Tab navigation reaches primary controls, `Escape` closes modals and focus returns to the trigger button, and `:focus-visible` is not suppressed.
7. **Pair CI with a 10-minute manual release check**: before major UI launches, run a quick keyboard-only pass + screen-reader smoke test (NVDA/VoiceOver) on the changed flow.

## Pitfalls
- Scanning only the unauthenticated homepage and declaring the whole app 'WCAG compliant'.
- Adding `axe.disableRules(['color-contrast'])` globally to silence one third-party widget instead of fixing or narrowly scoping the exception with a tracking ticket.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
