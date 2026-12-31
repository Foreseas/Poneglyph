---
name: read-roblox-game-source-code
description: "Read an unknown Roblox game project and find out how it was made: where the code lives (Rojo project, place file, roblox-ts), how many places there are, what starts first, how modules find each other, every remote and who checks it, how data is saved, what runs the game loop, who simulates enemies and objects, and what is outdated. Use to study an open-source game, to take over a project or to review one before changing it."
metadata:
  version: "1.0.0"
  tags: "roblox-code-reading, roblox, architecture, open-source, code-review, rojo, project-analysis"
  requires: "code-reading"
  example-task: "Here is the source of a Roblox game from GitHub. Explain how it is built before I change anything."
  basis: "Method used to read five open-source Roblox games in December 2026 (Zombie Strike, Miner's Haven, Vesteria, Slither, Traitor)"
  not-checked: "the method was applied to these five projects only"
---

# Read Roblox game source code

A Roblox game is not one program. It is a server program, a client program per player, shared data, and a world file full of models that may contain scripts of their own. To understand a game, answer the same eleven questions in the same order and write one page. Do not start by reading the biggest file.

**What the reading is for.** The result is an understanding of that project: to take it over, to review it, or to see how one problem was solved. It is not a plan for the person's own game. If they build something afterwards, carry over the pattern that answers their question and nothing of the studied game's content, names, numbers or feature list. If they asked about one system only, answer the questions that touch it and skip the full page.

## Where the code is

| What you find | What it means | Start with |
| --- | --- | --- |
| `*.project.json` | a Rojo project: it maps folders on disk to services of the game | the project file: it is the map |
| `.rbxl` or `.rbxlx` only | everything is inside the place file | open it in Studio, or look for an extracted `src` folder; the readme often names the tool |
| `src/**/*.ts`, `package.json` with `@rbxts/...` | roblox-ts: TypeScript compiled to Luau | `src`, never the compiled `out` or `include` |
| `Packages/`, `vendor/`, git submodules | code of other people | skip it, but note which libraries are used |
| several project files (`hub.project.json`, `mission.project.json`) | one repository builds several places | compare the files: what is shared, what differs |

In a project file, look at `$ignoreUnknownInstances`. Where it is true, the folder is only added to what is already in the place: models, maps and often more scripts live in the place file and are **not** in the repository. Say so in your report; you have not seen that part.

## Eleven questions

1. **How many places?** Search for `TeleportService`, `PlaceId`, a module with place ids. A lobby and a match place are two programs that share code.
2. **What starts first?** List all `*.server.lua(u)` and `*.client.lua(u)` files (in a place file: every Script and LocalScript). One loader script and many modules, or dozens of independent scripts?
3. **How do modules find each other?** Plain `require` by path, a loader that calls `init(modules)` on each, or a framework (services and controllers, dependency injection).
4. **What crosses the network?** List every remote: search `RemoteEvent`, `RemoteFunction`, `OnServerEvent`, `OnServerInvoke`, `FireServer`, `InvokeServer`, or the file where a remote library declares them. For each one: who sends, what arguments, what the server checks. This list is the real interface of the game.
5. **Where is the truth for each number?** Money, health, inventory: an attribute, a value object, a table in a module, a state store? Is the client's copy only a mirror?
6. **How is data saved?** Search `DataStore`. Which library, what the default data is, whether there are versions and migrations, what happens when loading fails, when it saves, what happens on shutdown (`BindToClose`).
7. **What runs the game?** A round handler, a game mode object, a state machine, a tick loop, or nothing central (sandbox, tycoon). Find the function that decides "the match is over".
8. **Is content data or code?** Tables of items, enemies, quests and levels show how the designers worked and where a new item would go.
9. **Who simulates what?** Search `SetNetworkOwner`. Do enemies exist as full models on the server, as one part with the model drawn by clients, or only as numbers in a table? Who detects hits: client, server or both?
10. **How is the interface built?** Instances made in Studio with scripts inside, or a library (Roact or React, Fusion) with a state store? How does server state reach it?
11. **How is the game operated?** `ProcessReceipt` and passes, admin commands, analytics, soft shutdown, a test place, tests (`*.spec.*`), lint and deploy scripts.

## Searches that answer most of it

```text
rg --files src | rg "\.(server|client)\.(lua|luau|ts)$"               entry points
rg -n "OnServerEvent|OnServerInvoke" src                              what the server accepts
rg -n "DataStore|ProfileStore|ProfileService|DataStore2|lapis" src    saving
rg -n "TeleportService|ReserveServer|TeleportAsync" src               places and private servers
rg -n "SetNetworkOwner" src                                           who simulates
rg -n "ProcessReceipt|UserOwnsGamePassAsync" src                      purchases
rg -n "BindToClose" src                                               shutdown
rg -c "" src | sort -t: -k2 -n -r | head -25                          biggest files (lines per file)
```

The biggest files are where the game grew without a plan. Read them last, and only the parts the questions point to.

## Reading order

1. Readme, licence, project files. Ten minutes.
2. Folder tree with file counts per folder. The names of folders and handler files are a feature list.
3. Entry points and the loader.
4. The remote list (question 4). Then the data layer (question 6). These two tell you how careful the authors were.
5. One feature from end to end, the most important one: from the player's input to the saved result. Follow it through client, remote, server check, state change, replication and interface.
6. Only then the special parts you came for.

## What to write down

One page with: places and what each does; start-up; table of remotes with their checks; where each important value lives; save format and when it is saved; the loop; who simulates enemies and objects; libraries; what is not in the repository; what is outdated; three patterns worth reusing, each with the kind of game it fits; three things to avoid.

Give file paths and line numbers for every claim. Mark what you read, what you only searched, and what you did not see.

## Traps

- **Old code is not wrong code, but old APIs are.** A game from 2019 or 2020 uses `wait`, `spawn`, `:connect`, `tick`, `SetPrimaryPartCFrame`, `ReserveServer`, `BodyVelocity`, the old chat. Learn the structure, not the calls. Look up the current replacement before you write anything.
- **A finished game shows what survived, not what was planned.** Workarounds, commented-out checks and "legacy" branches are history. Ask what problem each one solved.
- **Scripts inside models.** Machines, tools and maps may carry their own scripts that never appear in `src`.
- **Trust decisions look like bugs.** A co-op game may let clients report their own hits on purpose. Note the decision and what kind of game it is safe for.
- **The licence covers code, not the brand.** Most open games allow reuse of code but not of the name, characters or art. Learn how it is built; do not rebuild that game.
- **A feature list is not a to-do list.** What the studied game has says nothing about what the person's game needs.
- **Size is not quality.** Some authors say in the readme that their code is a patchwork. Believe them.

## Sources

- The method is the one behind `learn-from-open-source-roblox-games` and the `lessons-from-roblox-...` skills.
- Rojo: [Project format](https://rojo.space/docs/v7/project-format/)
- Roblox Creator Docs: [Client-server runtime](https://create.roblox.com/docs/projects/client-server),
  [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
