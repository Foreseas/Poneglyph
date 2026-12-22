# Automate accessibility testing in CI: background

## Notes
Running `@axe-core/playwright` inside existing E2E tests adds only seconds to CI runtime while stopping the most common accessibility regressions before merge.

## Result format
CI accessibility setup: Playwright + axe-core helper snippet, WCAG tag/severity gate policy, keyboard-focus test assertions and manual smoke-test companion checklist.

## Failure cases
- Color-contrast checks flake on elements over dynamic hero images or animations: disable animations via `reducedMotion: 'reduce'` in Playwright test context and test text contrast over worst-case solid fallback backgrounds.
- Third-party embedded iframe fails axe rules you cannot edit: exclude only that specific iframe selector with a documented comment and file an accessibility bug with the vendor.

## Sources (checked 2026-12-20)
- W3C WAI, Web Content Accessibility Guidelines (WCAG) 2.2 & Evaluation Tools Overview (w3.org/WAI/test-evaluate)
- Playwright & Deque axe-core Documentation, Accessibility Testing (playwright.dev/docs/accessibility-testing)
- Primary guidance reference: https://github.com/dequelabs/axe-core/blob/develop/doc/API.md
