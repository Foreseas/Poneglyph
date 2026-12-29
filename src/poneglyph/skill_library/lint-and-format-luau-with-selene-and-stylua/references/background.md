# Lint and format Luau with Selene and StyLua: background

## Notes
StyLua mainly follows the Roblox Lua Style Guide with a few deviations. Selene's stated priority is that diagnostics should not be wrong even if not every problem is found. Both tools are MPL-2.0 licensed.

## CI commands
```bash
# one CI command; && keeps a Selene failure from being hidden
selene src && stylua --check src
```

## Result format
selene.toml and .stylua.toml in the repo, pinned tool versions, and CI commands that fail on lint errors or unformatted files.

## Failure cases
- Selene errors on 'game': std not set to roblox.
- CI passes although files are unformatted: --check missing.
- Test files flagged for TestEZ globals: testez std not configured.

## Sources
- Selene, Roblox Guide: https://github.com/Kampfkarren/selene/blob/master/docs/src/roblox.md
- Selene, Configuration: https://github.com/Kampfkarren/selene/blob/master/docs/src/usage/configuration.md
- StyLua README: https://github.com/JohnnyMorganz/StyLua
