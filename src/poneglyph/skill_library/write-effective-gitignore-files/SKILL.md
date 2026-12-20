---
name: write-effective-gitignore-files
description: "use this when creating or cleaning up a repository's .gitignore file and global Git ignore rules: separating project build/dependency ignores from personal OS/editor ignores, using leading slashes, trailing slashes and negation (!) correctly, ignoring already-tracked files safely with git rm --cached, and checking why a file is ignored with git check-ignore. Not for removing secrets from Git history."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "git, gitignore, version-control, repository-hygiene, configuration"
  example-task: "Create a clean .gitignore for a Python and Node.js monorepo and untrack an accidentally committed build folder."
---

# Write effective .gitignore files

## Rules
1. **Separate project ignores from personal ignores**:
   - Repo `.gitignore`: language build outputs, dependency dirs, test coverage, local env files (`node_modules/`, `dist/`, `__pycache__/`, `.venv/`, `.env`, `.env.local`).
   - Personal global ignore (`git config --global core.excludesFile ~/.config/git/ignore`): OS/IDE artefacts (`.DS_Store`, `Thumbs.db`, `.idea/`, `*.swp`).
2. **Keep `.env.example` tracked** while ignoring `.env`:
   ```gitignore
   .env
   .env.*
   !.env.example
   ```
3. **Know pattern syntax**:
   - `build/` (trailing slash) matches directories only;
   - `/dist/` (leading slash) anchors to the directory containing that `.gitignore`;
   - `*.log` matches at any depth;
   - `!important.log` un-ignores — **cannot** re-include a file inside an ignored parent directory (un-ignore the directory first).
4. **Stop tracking an already-committed file**: `.gitignore` only affects untracked files; run `git rm --cached <file>` to untrack without deleting locally.
5. **Debug mysterious ignores**: run `git check-ignore -v <path>` to see the exact file and line matching it.

## Pitfalls
- Ignoring `package-lock.json` or `poetry.lock` on applications (commit lockfiles for reproducible deploys).
- Assuming `.gitignore` removes a secret that was already committed (it does not — rotate the exposed credential immediately; any Git history rewrite is a separate, coordinated repo-admin decision outside `.gitignore` setup).

## Output
Grouped, commented `.gitignore` file plus optional global ignore snippet and `git rm --cached` commands.

## Common failure cases
- Secret already pushed: rotate/revoke the credential immediately; handle any history rewrite as a separate coordinated team decision (see GitHub's sensitive-data removal guidance).
- Nested packages need different rules: place a local `.gitignore` inside the subdirectory.

See `references/background.md` for background notes, example prompt, and sources.
