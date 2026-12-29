---
name: set-up-a-rojo-project-with-git
description: "use this when starting or converting a Roblox game to a file-based workflow with Rojo, syncing Luau files from disk into Studio, putting the project under Git, or when files sync to the wrong place or overwrite Studio content (Rojo einrichten, Rojo Projekt, Git Roblox, externes Editor, default.project.json, Sync)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Rojo, Fully managed Rojo, Compare file-based workflows and External tools were opened, plus the Rojo docs pages Project Format and Sync Details; install commands, project fields, file-name rules, ignoreUnknownInstances, managed modes and sync limits below were compared with those pages 2026-12-29: Rojo source plugin/src/Reconciler/diff.lua (master) keeps unknown children when ignoreUnknownInstances is true; the project-format page words the field as deletion. Both are named. Example project follows the Rojo 7.8.1 place template, which maps src/server and src/client to child instances."
  not-checked: "commands were not run and nothing was synced to Roblox Studio; project file examples are original; Rojo is a community tool not maintained by Roblox"
  resources: "references/background.md"
  tags: "roblox, rojo, git, tooling, project-setup, version-control"
  example-task: "Move a Studio game's scripts to disk with Rojo, commit them to Git, and keep artists working in Team Create."
---
# Set up a Rojo project with Git

## When to use / not
- Teams or solo developers who want external editors, Git history and CI for Roblox code.
- Not for small Studio-only projects (Script Sync or plain Studio may be enough).

## Steps
1. Choose how much Rojo manages: partially managed (Rojo manages code, Git is the source of truth for code, places and assets stay on Roblox with Team Create and packages; recommended for most teams) or fully managed (everything in Git, CI builds and publishes places; no Team Create).
2. Pin tool versions with a toolchain manager such as Rokit (rokit.toml lists tools and versions; rokit install).
3. Install the Rojo Studio plugin from the Creator Store or with rojo plugin install.
4. Create a project with rojo init my-game, or import an existing place (syncback). Build with rojo build -o my-game.rbxl.
5. Edit default.project.json: name and tree are required; $path pulls files from disk; $className sets the class; $ignoreUnknownInstances decides whether instances Rojo does not know about are kept. The Rojo source keeps unknown children when it is true and deletes them when it is false (default false when $path is set, otherwise true). The project-format page words the field as whether unknown instances "should be deleted"; the source and that wording disagree, so test a copy before the first sync. Use servePlaceIds to avoid syncing into the wrong place.
6. Follow file naming: folders become Folders; *.server.lua(u) becomes a Script, *.client.lua a LocalScript, other .lua files a ModuleScript; init.lua / init.server.lua / init.client.lua turn their folder into that script; *.model.json describes instances such as RemoteEvents.
7. Run rojo serve, open the built place in Studio, connect the plugin, and edit files in your editor.
8. Put the project in Git: commit source, project files and lockfiles; ignore build outputs (*.rbxl, *.rbxlx) and generated folders.
9. Know live-sync limits: some data cannot sync live through the plugin (binary data such as Terrain and CSG, MeshPart.MeshId, HttpService.HttpEnabled); build a place file instead.

## Example default.project.json
```json
{
  "name": "my-game",
  "tree": {
    "$className": "DataModel",
    "ReplicatedStorage": {
      "$className": "ReplicatedStorage",
      "Shared": { "$path": "src/shared" }
    },
    "ServerScriptService": {
      "$className": "ServerScriptService",
      "Server": { "$path": "src/server" }
    },
    "StarterPlayer": {
      "$className": "StarterPlayer",
      "StarterPlayerScripts": {
        "$className": "StarterPlayerScripts",
        "Client": { "$path": "src/client" }
      }
    }
  }
}
```

## Pitfalls
- Setting $ignoreUnknownInstances false on a service that artists edit in Studio lets the sync delete instances Rojo does not know about. The project-format page words the field the other way round; the Rojo source keeps unknown children when the value is true.
- Naming a server script .lua makes it a ModuleScript, which never runs by itself.
- Two init scripts in one folder.
- Editing a fully managed place by hand: the next build or CI publish overwrites it.
- Different Rojo versions across a team; pin versions.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
