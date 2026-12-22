---
name: lint-shell-scripts-with-shellcheck
description: "use this when you want to catch quoting bugs, word splitting, unsafe globbing and portability issues in sh/bash scripts with ShellCheck locally and in CI, and decide when a narrow disable is justified. Not for writing new scripts from scratch (see write-robust-bash-scripts)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "shellcheck, bash, linting, ci, code-quality"
  example-task: "Add ShellCheck to CI for 30 deploy scripts and fix the most dangerous warnings first."
---
# Lint shell scripts with ShellCheck

## When to use / not
- Use for any repository with shell scripts.
- Not for formatting (use shfmt for that).

## Steps
1. Run `shellcheck --severity=info scripts/*.sh` (note: SC2086 is `info` severity, so `--severity=warning` misses it); use `-x` to follow sourced files ONLY on trusted repos (avoid following arbitrary external paths on untrusted PRs), and set dialect via shebang or `-s bash`.
2. Fix by risk: SC2086/SC2046 (unquoted expansion), SC2164 (cd without || exit), SC2155 (declare and assign hides exit code), SC2010/SC2012 (parsing ls).
3. Disable only per line with a reason (`# shellcheck disable=SC2034 # used by sourced config`) and verify suppressions remain necessary/accurate after edits (re-test that removing the suppression triggers only the expected code).
4. Put shared settings in .shellcheckrc (e.g. external-sources=true, shell=bash).
5. In CI fail on `--severity=info` (or `--severity=warning` only if SC2086/info rules are intentionally opted out) and find scripts with `git ls-files '*.sh'` plus shebang detection.
6. Re-run after each fix batch and record counts.

## Pitfalls
- File-wide disable comments: hide new real bugs.
- Linting bash scripts as sh: floods false positives.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
