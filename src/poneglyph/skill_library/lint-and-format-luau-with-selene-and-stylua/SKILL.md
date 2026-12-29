---
name: lint-and-format-luau-with-selene-and-stylua
description: "use this when setting up linting or formatting for Luau code in a Roblox project, when Selene reports Roblox globals such as game or workspace as undefined, when code style differs between teammates, or when CI should fail on lint or format problems (Luau linten, Code formatieren, Selene einrichten, StyLua, Code-Stil, undefinierte Globale)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Selene docs in the GitHub repo Kampfkarren/selene (docs/src/roblox.md, docs/src/usage/configuration.md) and the StyLua README (JohnnyMorganz/StyLua) were opened; std = 'roblox', roblox+testez, standard library update behaviour, --check and configuration defaults below were compared with those files 2026-12-29: StyLua README on Luau builds and ignore comments, and the Selene Roblox guide."
  not-checked: "Selene and StyLua were not installed or run; commands are quoted from the tool docs; config values are examples"
  resources: "references/background.md"
  tags: "roblox, luau, selene, stylua, linting, formatting, ci"
  example-task: "Add Selene and StyLua to a Roblox Rojo project and make CI fail when code is not lint-clean or formatted."
---
# Lint and format Luau with Selene and StyLua

## When to use / not
- Any Luau project that wants consistent style and static lint checks outside Studio.
- Not for roblox-ts projects, which use ESLint and Prettier.

## Steps
1. Install Selene and StyLua, preferably pinned through Rokit. Use a StyLua build with Luau support. Official release binaries include it; a plain `cargo install stylua` builds Lua 5.1 only, so add `--features luau`.
2. Create selene.toml with std = "roblox". Without it Selene reports Roblox globals such as game as undefined; with it Selene generates the Roblox standard library automatically and enables Roblox-specific lints.
3. The generated Roblox standard library refreshes automatically every 6 hours; run selene update-roblox-std for an immediate update. For offline or pinned setups use roblox-std-source = "pinned" (file roblox.yml).
4. If tests use TestEZ globals, add a testez.yml and set std = "roblox+testez".
5. Run selene src to lint.
6. Create .stylua.toml in the project root. Defaults: column_width 120, indent_type Tabs, indent_width 4, quote_style AutoPreferDouble, line_endings Unix.
7. Format with stylua src; in CI use stylua --check src, which reports files that need formatting without writing them.
8. To keep an intentional layout, put `-- stylua: ignore` before a single statement, or wrap several statements in `-- stylua: ignore start` and `-- stylua: ignore end`. Ignoring does not cross scope boundaries.
9. In CI, make sure each failure fails the job: chain `selene src && stylua --check src` or run them as separate steps.

## Example configuration
`selene.toml`:

```toml
std = "roblox"
```

`.stylua.toml`:

```toml
column_width = 120
indent_type = "Tabs"
quote_style = "AutoPreferDouble"
line_endings = "Unix"
```

## Pitfalls
- Missing std = "roblox": many false 'undefined' warnings.
- Running stylua without --check in CI rewrites files but does not fail the job as a check.
- Different tool versions across the team give different results; pin them.
- Selene generating the standard library needs internet access unless pinned.
- Two unchecked commands in one CI script whose exit status is only that of the last command.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
