---
name: build-roblox-experiences
description: Architect and build complete Roblox experiences with server-authoritative state, modular Luau services, Rojo-based workflows, and a playable core loop. Use when starting a Roblox game, restructuring a Roblox project, or wiring gameplay, UI, remotes, and data together.
metadata:
  version: "1.0.0"
  tags: "roblox, architecture, game-development, rojo, luau, project"
  requires: "code-reading, code-editing"
  example-task: "Build a modular Roblox tycoon with Rojo, server-authoritative saves, and a working UI."
  resources: "references/architecture.md, references/tooling-and-testing.md, references/sources.md"
---

# Build Roblox experiences

Roblox experiences are multiplayer by default and run as a server plus one client per
player. Build around that split rather than treating it as a single-player game with
networking added later. The server owns canonical state; each client owns input,
camera, audio, animation, and presentation.

## Start with one vertical slice

Define the smallest loop that is worth playing: join, load, spawn, perform one core
action, receive a reward, persist it, and see it again after rejoining. Build that slice
end to end before adding systems around it. When changing an existing project, trace the
same loop through its current scripts first and preserve the parts that work.

Name the player's main action, the server's authority over its outcome, the data it
changes, and how the client learns the result. If any of those are unclear, settle them
before writing UI or content.

## Establish ownership

Put canonical state and rules on the server. Clients send intent, never outcomes.
Keep shared modules pure so both sides can use them without trusting client-computed
results. UI and visual effects subscribe to replicated state; they do not decide
currency, damage, unlocks, or inventory contents.

Use a small, explicit service boundary on each side. A service owns one domain and
exposes functions and signals; other services depend on that interface instead of
reaching into its tables. Keep remotes behind a named boundary, not scattered through
gameplay code.

## Lay out the project

Use the standard Roblox containers as architectural boundaries:

- `ServerScriptService` for server services, bootstrap, and authoritative controllers.
- `ReplicatedStorage` for shared pure modules, config, and remote entry points.
- `StarterPlayerScripts` for client controllers and input systems.
- `StarterGui` for screen UI templates; `PlayerGui` for runtime instances.
- `ServerStorage` for models and assets that clients do not need yet.
- `ReplicatedFirst` only for the loading screen and what it immediately needs.

For a code-first project, put those containers in the Rojo project file rather than
collecting loose scripts by hand. Keep one bootstrap on each side; it constructs
services/controllers in dependency order, then starts them. A framework such as Knit
can provide this pattern, but it is archived, so prefer a small in-project equivalent
unless the codebase already depends on it.

## Wire the lifecycle

Handle `PlayerAdded` for players who join after the handler is connected, and iterate
`Players:GetPlayers()` for players already present when the server starts. Wait for
data to load before enabling actions that read or write it. Reapply character-dependent
state on every `CharacterAdded`, because respawns replace the model.

On `PlayerRemoving`, release the character's connections, player-keyed tables, and any
data lock. On `BindToClose`, flush and release remaining player data within its time
budget. When instance streaming is on, treat `Workspace` children as temporary on the
client: wait for or request them, and do not cache them forever.

## Build in vertical slices

For each new system, implement in this order: data shape, pure rules, server service,
remote/state replication, client controller, then UI and effects. Add a test for the
pure rules and for one rejected case. Keep payloads small and send changes when they
happen, not every frame.

Use the bundled references for module boundaries and examples from open-source games,
and for the Rojo/Wally/test workflow. The method above stands alone.

## Verify

Playtest with at least two clients in Studio and check the server and both client views.
Exercise join, respawn, leave, rejoin, and a second player affecting shared state. Use
device emulation for layout and input, and a real or representative low-end device for
performance. Confirm that a failed data load cannot be saved over real data, and that
an invalid or rapid remote call changes nothing.

Read [architecture](references/architecture.md) for a service layout, lifecycle
checklist, and what to borrow from open-source Roblox games. Read
[tooling and testing](references/tooling-and-testing.md) for a Rojo-first workflow and
test plan. Read [sources](references/sources.md) for the docs and repositories behind
these recommendations.
