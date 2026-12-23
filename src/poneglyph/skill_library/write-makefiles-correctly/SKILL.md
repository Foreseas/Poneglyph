---
name: write-makefiles-correctly
description: "Use this when using GNU Make as a task runner or build tool. Covers tabs vs spaces, .PHONY targets, each recipe line running in its own shell (.ONESHELL), variables (= vs :=), automatic variables, pattern rules, failing on errors in pipelines, and portable help targets."
metadata:
  version: "1.0.0"
  tags: "make, makefile, gnu-make, task-runner, phony, build-automation, cli"
  example-task: "Our Makefile's 'test' target does nothing when a test directory exists, cd in one line does not apply to the next, and errors in pipes are ignored. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write makefiles correctly

## Decision table

| Situation | Do |
| --- | --- |
| Targets that are commands, not files | declare .PHONY |
| Multi-line shell logic in one recipe | .ONESHELL: or join with && and backslashes |
| Pipelines must fail on errors | SHELL := bash and .SHELLFLAGS := -eu -o pipefail -c |
| Expensive variable computed once | := (simple expansion), not = |

## Commands and code

```make
SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help
.PHONY: test lint help
test: ## run tests
	pytest -q | tee test.log
help: ## list targets
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "%-12s %s\n", $$1, $$2}'
```

## Pitfalls

- Recipe lines must start with a tab character; spaces give 'missing separator'.
- $ in shell commands must be written $$ inside Makefiles.
- A file or directory named like a non-phony target makes Make think it is up to date.
- macOS ships GNU Make 3.81 (old); features like .ONESHELL need 3.82+.
