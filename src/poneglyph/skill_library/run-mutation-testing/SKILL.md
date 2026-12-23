---
name: run-mutation-testing
description: "Use this when you need to know whether tests actually catch bugs, beyond line coverage. Covers mutation testing tools (Stryker for JS/TS/.NET, PIT for Java, mutmut/cosmic-ray for Python, cargo-mutants), scoping runs to changed code, reading survived mutants, equivalent mutants, and CI budgets."
metadata:
  version: "1.0.1"
  tags: "mutation-testing, stryker, pitest, mutmut, cargo-mutants, test-quality, coverage"
  example-task: "Coverage is 92% but bugs keep slipping through in pricing code. Measure test strength with mutation testing and fix weak tests."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Run mutation testing

## Decision table

| Situation | Do |
| --- | --- |
| Java | PIT (pitest) with targetClasses for the module |
| JS/TS or C# | Stryker (stryker-js, Stryker.NET), incremental mode |
| Python | mutmut run --paths-to-mutate src/pricing |
| Rust | cargo mutants --in-diff for changed code |

## Commands and code

```bash
npx stryker run --incremental
mvn org.pitest:pitest-maven:mutationCoverage -DtargetClasses='com.acme.pricing.*'
mutmut run && mutmut results   # paths: [tool.mutmut] source_paths = ["src/pricing"] in pyproject.toml
cargo mutants --in-diff <(git diff origin/main)
```

## Pitfalls

- Run on critical modules or diffs only; whole-repo runs take hours.
- Survived mutants that cannot change behaviour (equivalent mutants) exist; mark and move on.
- A survived mutant means a missing assertion, not missing coverage; add an assertion on the result that changes.
- Flaky or slow tests make mutation runs useless; fix them first.
