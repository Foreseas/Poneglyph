---
name: set-up-roblox-projects-with-rojo
description: "Set up a Roblox project on disk with Rojo so that code lives in files and Git: Rokit for pinned tool versions, the project file and how folders map to services, file naming for server, client and module scripts, serve and build, partly or fully managed projects, Wally packages, linting and formatting, and protecting what artists build in Studio. Use for VS Code workflows, version control and CI."
metadata:
  version: "1.0.0"
  tags: "rojo, roblox, rokit, wally, selene, stylua, git-workflow, project-json"
  requires: "code-reading, code-editing"
  example-task: "Set up my Roblox game so that I can edit the scripts in VS Code with Git, and sync them into Studio."
  basis: "Roblox Creator Docs (state of 2026-12-31) and the Rojo documentation"
  not-checked: "commands were not run for this skill; tool versions change, so look up the current ones"
---

# Set up Roblox projects with Rojo

Rojo is a community tool that syncs files from a folder into Studio and builds place files from them. With code on disk you get Git, reviews, your own editor and automated checks. It is not made by Roblox and can change.

## Decide how much Rojo manages

| | Partly managed | Fully managed |
| --- | --- | --- |
| In Git | code only | code, models, the whole place |
| Map and assets | stay in Studio, edited with Team Create | built from files |
| Publishing | from Studio | by a build in CI |
| Good for | most teams, any team with builders | code-heavy games, tools, libraries |

Start partly managed unless you know you need the other. Roblox's own guide recommends it for most teams.

## Install with pinned versions

Use Rokit so that everybody has the same tool versions. In the project folder:

```toml
# rokit.toml
[tools]
rojo = "rojo-rbx/rojo@7.7.1"
wally = "upliftgames/wally@0.3.2"
selene = "kampfkarren/selene@0.28.0"
stylua = "johnnymorganz/stylua@2.1.0"
```

The versions above are examples; look up the current releases. Then `rokit install`. Install the Studio plugin once with `rojo plugin install`, and keep plugin and server on the same version.

## The project file

This is a start for a new project. In an existing one, keep its tree and folder names and change only what is needed.

```json
{
  "name": "my-game",
  "servePlaceIds": [0],
  "tree": {
    "$className": "DataModel",
    "ReplicatedStorage": {
      "$ignoreUnknownInstances": true,
      "Shared": { "$path": "src/shared" },
      "Packages": { "$path": "Packages" }
    },
    "ServerScriptService": {
      "$ignoreUnknownInstances": true,
      "Server": { "$path": "src/server" }
    },
    "StarterPlayer": {
      "StarterPlayerScripts": {
        "$ignoreUnknownInstances": true,
        "Client": { "$path": "src/client" }
      }
    }
  }
}
```

- `$path` maps a folder on disk to a place in the tree.
- `$ignoreUnknownInstances: true` tells Rojo to leave alone what it did not create. Without it, Rojo deletes what builders added to that service. Set it on every service that people also edit in Studio.
- `servePlaceIds` lets Rojo sync only into the listed places, so nobody syncs the project into the wrong game. The `0` is a placeholder: put in the place ids of this game, or leave the line out until they are known.

## File names decide the script type

| File | Becomes |
| --- | --- |
| `name.server.luau` | `Script` |
| `name.client.luau` | `LocalScript` |
| `name.luau` | `ModuleScript` |
| a folder with `init.luau` (or `init.server.luau`, `init.client.luau`) | that script, with the other files as children |
| `name.model.json`, `name.rbxm` | instances |
| `name.meta.json` | properties and attributes for the file beside it |

A common layout: `src/server`, `src/client`, `src/shared`, with one small start script on each side that requires the modules.

## Daily work

1. `rojo serve` in the project folder.
2. In Studio open the place, connect in the Rojo plugin.
3. Edit files; they appear in Studio at once. Test in Studio as usual.
4. Commit in Git.

- The files are the truth for everything under a `$path`. Edits made to those scripts in Studio are overwritten by the next sync. Agree in the team: code on disk, world in Studio.
- `rojo build -o game.rbxl` builds a place file from the project, for fully managed projects and for checks.
- `rojo sourcemap default.project.json -o sourcemap.json` gives the Luau language server the tree, so autocomplete knows `ReplicatedStorage.Shared.X`.
- An existing game is brought to disk with Rojo's syncback or by exporting scripts once. Do it in a copy first.

## Packages, lint, format

- **Wally** installs libraries listed in `wally.toml` into a `Packages` folder. Commit `wally.toml` and `wally.lock`; decide in the team whether `Packages` itself is committed.
- **Selene** finds mistakes such as unused variables and deprecated calls; use the `roblox` standard library in `selene.toml`.
- **StyLua** formats; run it on save and check it in CI so that diffs stay about content.
- **Luau language server** in the editor for types and autocomplete; put `--!strict` at the top of new modules.
- In CI run `selene src`, `stylua --check src` and `rojo build`. A build that fails catches a broken project file before a person does.

## Git habits

- `.gitignore`: built `.rbxl` and `.rbxlx` files, `sourcemap.json`, lock files of Studio (`*.rbxl.lock`).
- Never commit API keys or cookies. CI gets them from its secret storage.
- Small commits per change; a pull request per feature. Binary model files do not merge, so only one person changes such a file at a time.

## Troubles

| Symptom | Fix |
| --- | --- |
| Sync fails or differs between machines | different versions; pin in `rokit.toml`, run `rokit install`, update the plugin |
| Code landed in the wrong place | add `servePlaceIds` |
| Rojo deleted builders' work | `$ignoreUnknownInstances` on shared services; restore from version history |
| Script is a ModuleScript instead of a Script | file name lacks `.server` or `.client` |
| Autocomplete does not know the tree | generate the sourcemap and point the language server at it |

Studio also has its own script sync to disk. If the team only wants an external editor without Git workflows, look at that first.

## Sources

- Roblox Creator Docs: [Rojo](https://create.roblox.com/docs/projects/rojo),
  [Partially managed Rojo](https://create.roblox.com/docs/projects/rojo/partially-managed),
  [Fully managed Rojo](https://create.roblox.com/docs/projects/rojo/fully-managed),
  [Rojo Syncback](https://create.roblox.com/docs/projects/rojo/syncback),
  [Third-party tools](https://create.roblox.com/docs/projects/external-tools)
- [Rojo documentation](https://rojo.space/docs/v7/), [Rokit](https://github.com/rojo-rbx/rokit)
