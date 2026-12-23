---
name: package-python-projects
description: "Use this when creating or fixing packaging for a Python library or application: pyproject.toml, build backends, src layout, entry points, including data files, versioning, building wheels and publishing with trusted publishing. Covers setup.py migration and editable installs."
metadata:
  version: "1.0.1"
  tags: "python-packaging, pyproject-toml, wheels, src-layout, entry-points, pypi, trusted-publishing"
  example-task: "Our Python package uses setup.py, imports work in tests only because of the repo root on sys.path, and data files are missing from the wheel. Modernize packaging."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Package python projects

## Decision table

| Situation | Do |
| --- | --- |
| New project | pyproject.toml with [build-system] (hatchling, setuptools>=61, flit-core, or uv_build) and [project] metadata |
| Tests pass by accident from repo root | src/ layout so tests run against the installed package |
| CLI commands | [project.scripts] entry points |
| Publish from CI | PyPI trusted publishing (OIDC), no API tokens |

## Commands and code

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
[project]
name = "acme-tools"
version = "1.4.0"
requires-python = ">=3.10"
dependencies = ["httpx>=0.27"]
[project.scripts]
acme = "acme_tools.cli:main"
# build: python -m build   check: twine check dist/*
```

## Pitfalls

- By default package data must be inside the package directory (and included by the backend) to land in the wheel; files elsewhere need explicit mapping (e.g. Hatch force-include).
- Libraries should declare loose dependency ranges; apps pin with a lockfile.
- Installing the sdist and the wheel in a clean venv in CI catches missing files.
- Version mismatch between __version__ and metadata: read it with importlib.metadata.version().
