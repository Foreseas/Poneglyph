---
name: stabilize-flaky-tests
description: "Fix tests that pass and fail without code changes because of timing, order dependence or shared state."
metadata:
  version: "1.0.0"
  tags: "flaky-tests, ci, testing, nondeterminism"
  example-task: "Our CI suite fails about one run in five with a different test each time."
---

# Stabilize flaky tests

Rerun the failing test in isolation, then remove sleeps and shared state.
