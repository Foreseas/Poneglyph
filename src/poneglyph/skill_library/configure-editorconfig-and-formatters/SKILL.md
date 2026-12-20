---
name: configure-editorconfig-and-formatters
description: "use this when setting up consistent code formatting across a team and multiple editors: adding a root .editorconfig for universal whitespace/newline rules, pairing one opinionated auto-formatter per language (Prettier, Ruff, gofmt, rustfmt), keeping linters separate from formatters so rules do not fight, and wiring fast check-only CI + optional pre-commit hooks. Not for custom ESLint business rules."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "tooling, editorconfig, code-formatting, prettier, ruff, developer-experience"
  example-task: "Configure .editorconfig, Prettier and ESLint together in a TypeScript repo without formatting conflicts."
---

# Configure EditorConfig and formatters

## Steps
1. **Add a root `.editorconfig`** (supported natively by JetBrains, Neovim and GitHub; VS Code requires the EditorConfig extension):
   ```ini
   root = true
   [*]
   charset = utf-8
   end_of_line = lf
   insert_final_newline = true
   trim_trailing_whitespace = true
   indent_style = space
   indent_size = 2
   [*.py]
   indent_size = 4
   [Makefile]
   indent_style = tab
   [*.md]
   trim_trailing_whitespace = false
   ```
2. **Pick one standard formatter per language** and keep defaults: Prettier (JS/TS/JSON/CSS), Ruff format (Python), `gofmt` (Go), `rustfmt` (Rust). Avoid customising 20 style flags.
3. **Separate formatting from linting**: turn off formatting rules in your linter (e.g. `eslint-config-prettier`) so linter and formatter never conflict.
4. **Ignore generated/vendored files** (`.prettierignore`, `exclude` in `pyproject.toml`) — never reformat lockfiles, minified bundles or third-party code.
5. **Enforce in CI with check mode** (`prettier --check .`, `ruff format --check .`) and document a single local fix command (`npm run format` / `make fmt`).
6. **Commit a `.git-blame-ignore-revs` file** if doing a one-time repo-wide reformat, and document the local Git setup (`git config blame.ignoreRevsFile .git-blame-ignore-revs`) so local `git blame` ignores it too.

## Pitfalls
- Mixing CRLF and LF across Windows/Linux contributors — pair `.editorconfig` with a `.gitattributes` (`* text=auto eol=lf`).
- Running slow full-repo formatters in a pre-commit hook instead of only on staged files.

## Output
`.editorconfig`, `.gitattributes`, formatter config snippet, CI check command and `.git-blame-ignore-revs` note.

## Common failure cases
- Existing repo with huge dirty history: format only changed files first or isolate the one-time reformat in its own commit listed in `.git-blame-ignore-revs`.

See `references/background.md` for background notes, example prompt, and sources.
