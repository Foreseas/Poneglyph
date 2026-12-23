---
name: write-stable-playwright-e2e-tests
description: "Use this when end-to-end browser tests with Playwright are flaky or slow. Covers web-first assertions with auto-waiting, role-based locators, avoiding waitForTimeout, test isolation with storageState auth, network mocking, traces for debugging failures, sharding and retries policy."
metadata:
  version: "1.0.1"
  tags: "playwright, e2e-testing, flaky-tests, locators, storagestate, test-sharding, browser-testing"
  example-task: "Our Playwright suite fails 10% of runs with timeouts on clicks and uses page.waitForTimeout everywhere. Make it stable and faster."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write stable playwright e2e tests

## Decision table

| Situation | Do |
| --- | --- |
| Waiting for UI | expect(locator).toBeVisible()/toHaveText() (auto-retry), never waitForTimeout |
| Finding elements | getByRole/getByLabel/getByTestId, not CSS chains or nth() |
| Login in every test | global setup saves storageState, tests reuse it |
| Debug CI failures | trace: 'on-first-retry' and open the trace viewer |

## Commands and code

```typescript
await page.getByRole('button', { name: 'Save' }).click();
await expect(page.getByRole('status')).toHaveText('Saved');
// playwright.config.ts
use: { trace: 'on-first-retry', storageState: 'auth.json' },  // holds live session cookies: gitignore it
retries: process.env.CI ? 2 : 0,
// npx playwright test --shard=1/4
```

## Pitfalls

- expect(await locator.isVisible()).toBe(true) does not retry; use the async web-first assertion.
- Tests sharing a user account and data interfere when run in parallel; create data per test.
- Retries hide flakiness; track flaky tests and fix them instead of raising retries.
- Third-party calls (analytics, payments) slow and flake tests; route and mock them.
