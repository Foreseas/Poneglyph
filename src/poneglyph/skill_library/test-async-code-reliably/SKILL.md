---
name: test-async-code-reliably
description: "Use this when tests for async Python, JavaScript or C# code hang, pass without running assertions, or are flaky. Covers pytest-asyncio modes and event loop scope, awaiting promises in Jest/Vitest, unhandled rejections in tests, async fixtures cleanup, and waiting for conditions instead of sleeps."
metadata:
  version: "1.0.2"
  tags: "async-testing, pytest-asyncio, jest, vitest, flaky-tests, promises, xunit"
  example-task: "Some of our Jest tests pass even when the code throws, and pytest-asyncio tests fail with 'event loop is closed'. Fix the test setup."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Test async code reliably

## Decision table

| Situation | Do |
| --- | --- |
| JS test calls async code | return or await the promise; use expect.assertions(n) for callbacks |
| Expect rejection | await expect(fn()).rejects.toThrow(...) |
| pytest-asyncio | asyncio_mode = auto, and match fixture loop scope with test loop scope |
| Waiting for side effects | poll with timeout (waitFor, tenacity) instead of sleep |

## Commands and code

```javascript
test('rejects bad input', async () => {
  await expect(createUser({})).rejects.toThrow('email required');
});
```

`pytest.ini`:

```ini
[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
```

## Pitfalls

- A missing await makes the test finish before the assertion runs; lint with no-floating-promises.
- Session-scoped async fixtures need a session-scoped loop, otherwise 'attached to a different loop' errors.
- xUnit v3 no longer supports async void tests (analyzer xUnit1049); use async Task.
- Fake timers and real promises interact badly; see stabilize-flaky-tests for controlling the clock.
