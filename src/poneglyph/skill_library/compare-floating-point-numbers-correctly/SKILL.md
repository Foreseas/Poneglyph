---
name: compare-floating-point-numbers-correctly
description: "Use this when code compares floats for equality, accumulates rounding errors, or tests fail on 0.1 + 0.2. Covers relative vs absolute tolerance, math.isclose/pytest.approx defaults, ULP comparisons, Kahan or fsum summation, NaN and signed zero behavior, and when to use decimals or integers instead."
metadata:
  version: "1.0.1"
  tags: "floating-point, ieee-754, isclose, rounding-error, nan, numerical, testing"
  example-task: "Tests asserting computed totals with == fail intermittently, and a sort with NaN values gives inconsistent order. Fix float handling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Compare floating point numbers correctly

## Decision table

| Situation | Do |
| --- | --- |
| Compare results | relative tolerance plus absolute tolerance near zero (math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)) |
| Tests | pytest.approx / assertAlmostEqual / toBeCloseTo with explicit tolerance |
| Summing many values | math.fsum or Kahan summation; sort small to large if needed |
| Money or exact decimal semantics | Decimal or integer minor units, not floats |

## Commands and code

```python
import math
math.isclose(0.1 + 0.2, 0.3)            # True (rel_tol 1e-9)
math.isclose(1e-15, 0.0)                # False: needs abs_tol
math.fsum([0.1] * 10) == 1.0            # True; sum() gave 0.9999999999999999 before Python 3.12
sorted(xs, key=lambda x: (math.isnan(x), x))  # NaNs last, consistent
assert result == pytest.approx(expected, rel=1e-6)
```

## Pitfalls

- NaN != NaN, and comparisons with NaN are all false, which breaks sorting and max/min.
- -0.0 == 0.0 is true but they print and divide differently.
- Relative tolerance alone fails for values near zero.
- Float results can differ across platforms, compilers and SIMD paths; do not hash or key on computed floats.
