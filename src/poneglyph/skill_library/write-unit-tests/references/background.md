# Write unit tests: background

## Notes
Unit tests should be fast, isolated, repeatable, self-validating and timely (F.I.R.S.T.). Test pyramid: many unit tests, fewer integration and end-to-end tests.

## Result format
Test files with named cases, coverage of edge cases, and run results.

## Failure cases
- Hard to test code: improve design (dependency injection).
- Flaky: isolate nondeterminism.
- Slow tests: remove I/O.

## Sources (checked 2026-12-18)
- Martin Fowler, Unit Test (martinfowler.com/bliki/UnitTest.html)
- pytest documentation (docs.pytest.org)
- Kent Beck, Test-Driven Development: By Example
