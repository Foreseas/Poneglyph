---
name: write-minimal-reproducible-examples
description: "use this when shrinking a failing project, test or crash into a minimal reproducible example (MRE) for a bug report, forum question or teammate: stripping code and data down to the smallest self-contained repro, pinning exact versions and commands, stating expected vs actual output, and verifying the repro runs from scratch. Not for general bug triage or writing non-repro bug reports."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "debugging, mre, bug-reports, troubleshooting, reproduction, open-source"
  example-task: "Reduce a failing React and Vite app down to a minimal reproducible example for a GitHub bug report."
---

# Write minimal reproducible examples

## Steps
1. **Confirm reproducibility** (if deterministic, reproduce on demand; if intermittent, run a bounded loop and record exact trial counts such as `fails 6/50 runs`).
2. **Strip by halves (binary search)**: copy the failing case into a fresh temp folder, remove half the code/dependencies/config, re-run. If the bug disappears, restore that half and cut the other half. Repeat until removing any remaining line stops the bug.
3. **Make it self-contained (minimal, complete, verifiable)**:
   - Inline tiny mock data instead of referencing private DBs, internal URLs or 50 MB CSVs;
   - Remove unrelated frameworks, auth, styling and business logic;
   - Pin exact versions (`node -v`, `python --version`, package versions from lockfile, OS/arch).
4. **Verify from a clean state**: run your exact install + run commands in a brand-new directory or container and confirm the exact error appears.
5. **Write the report in 4 crisp blocks**:
   - **Environment**: OS, runtime, library version;
   - **Steps / Code**: copy-pasteable snippet or tiny public repo + exact command;
   - **Expected behaviour**: one sentence;
   - **Actual behaviour**: exact error message / stack trace (text, not a screenshot!).

## Pitfalls
- Pasting screenshots of code or stack traces (unsearchable, cannot be copy-pasted).
- Saying "it doesn't work" or "latest version" without exact versions or error output.
- Leaving private tokens or customer data inside sample payloads.

## Output
Clean 4-block bug report with minimal runnable snippet, exact versions and verified reproduction command.

## Common failure cases
- Intermittent race condition: include a small loop script (e.g. runs 100×) and report failure rate (e.g. 'fails ~8/100 runs').

See `references/background.md` for background notes, example prompt, and sources.
