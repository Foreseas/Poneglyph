---
name: write-unit-tests
description: "use this when writing unit tests for functions, classes or modules: choosing what to test, Arrange-Act-Assert structure, clear test names, edge cases and error paths, test doubles for dependencies, deterministic tests without time or network flakiness, and running tests in CI. Not for end-to-end browser tests or property-based testing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "testing, unit-tests, test-design, quality, automation, tdd"
  example-task: "Write unit tests for a function that calculates shipping costs."
---
# Write unit tests

## Steps
1. **Identify units** and behaviours, including edge cases and errors.
2. **Structure** Arrange – Act – Assert (Given – When – Then).
3. **Names** describe behaviour: `returns_free_shipping_when_total_above_threshold`.
4. **One behaviour per test**; multiple assertions ok if same behaviour.
5. **Edge cases**: empty input, boundaries, nulls, large values, invalid input.
6. **Test doubles**: stubs, fakes, mocks for external dependencies; do not mock the unit under test.
7. **Deterministic**: control time (inject clock), randomness (seed), no network or file system unless isolated.
8. **Independent**: no shared mutable state; order independent.
9. **Run often**; keep fast; run in CI.
10. **Maintain**: refactor tests with code; delete obsolete tests.

## Example (boundary & invalid-input coverage; rule: free when `total >= threshold`)
```python
@pytest.mark.parametrize("total,expected", [(49.99, 5.0), (50.0, 0.0), (50.01, 0.0)])
def test_shipping_cost_boundaries(total, expected):
    assert shipping_cost(total=total, threshold=50.0) == expected

def test_shipping_cost_rejects_negative_total():
    with pytest.raises(ValueError):
        shipping_cost(total=-1.0, threshold=50.0)
```

## Pitfalls
- Testing implementation details instead of behaviour.
- Brittle mocks.
- Flaky tests (see stabilize-flaky-tests).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
