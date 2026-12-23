---
name: manage-python-dependencies-with-lockfiles
description: "Use this when Python projects have unreproducible environments, dependency conflicts, or slow installs. Covers uv (lock, sync), pip-tools, Poetry, integrity-checked installs, separating direct and transitive deps, dependency groups (PEP 735), updating safely, and virtual environment hygiene."
metadata:
  version: "1.0.1"
  tags: "python-dependencies, uv, lockfile, pip-tools, poetry, virtualenv, reproducibility"
  example-task: "Our requirements.txt has unpinned packages and deploys break when a transitive dependency releases. Introduce locking."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Manage python dependencies with lockfiles

## Decision table

| Situation | Do |
| --- | --- |
| New or modern project | uv: uv add, uv lock, uv sync --frozen in CI |
| Existing pip workflow | pip-tools: requirements.in -> pip-compile --generate-hashes -> requirements.txt |
| Dev vs prod deps | dependency groups ([dependency-groups] dev = [...]) or separate .in files |
| Install in CI/prod | frozen/locked install with hashes; fail on lock drift |

## Commands and code

```bash
uv init && uv add 'fastapi>=0.115' && uv add --dev pytest
uv lock --upgrade-package httpx    # targeted update
uv sync --locked                    # CI: fail if lock is outdated (--frozen skips the check)
pip-compile --generate-hashes requirements.in
pip install --require-hashes -r requirements.txt
```

## Pitfalls

- pip install into the system interpreter breaks OS tools (PEP 668 externally-managed environments); always use a venv.
- Locks are platform-aware in uv and Poetry; pip-compile output is specific to the platform and Python version it ran on.
- Upgrading everything at once hides which update broke things; batch small updates with tests.
- Lockfiles must be committed for applications; libraries test against ranges.
