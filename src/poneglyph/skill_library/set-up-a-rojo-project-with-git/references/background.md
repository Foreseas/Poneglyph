# Set up a Rojo project with Git: background

## Notes
Rojo docs: default serve port 34872; emitLegacyScripts defaults to true. Roblox notes it is working toward first-party file-based workflows; until then the setups above reflect what works today. rojo upload with a security cookie exists but is discouraged compared with Open Cloud publishing via API key.

## Example .gitignore
```gitignore
# .gitignore (example)
*.rbxl
*.rbxlx
*.rbxm
!assets/**/*.rbxm
sourcemap.json
```

## Result format
A repository with default.project.json, src folders mapped to services, pinned tool versions, .gitignore, and a working rojo serve connection.

## Failure cases
- Scripts appear as ModuleScripts: wrong suffix.
- Studio content disappears after connect: `$ignoreUnknownInstances` is false, or `$path` is wrong. In the Rojo source, true keeps unknown children.
- Plugin cannot connect: rojo serve not running or wrong port.

## Sources
- Roblox Creator Docs, Rojo: https://create.roblox.com/docs/projects/rojo
- Roblox Creator Docs, Fully managed Rojo: https://create.roblox.com/docs/projects/rojo/fully-managed
- Roblox Creator Docs, Compare file-based workflows: https://create.roblox.com/docs/projects/file-based-workflows
- Rojo documentation, Project Format: https://rojo.space/docs/v7/project-format/
- Rojo documentation, Sync Details: https://rojo.space/docs/v7/sync-details/
