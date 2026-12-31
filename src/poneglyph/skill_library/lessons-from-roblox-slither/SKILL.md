---
name: lessons-from-roblox-slither
description: "Learn how the open-source Roblox game Slither was built with roblox-ts: the whole game as one state store on the server whose actions are sent to clients every tick, a world drawn as 2D interface with React instead of parts and characters, a fixed 20 Hz loop split into phases, inputs applied at the next tick, a spatial grid for collisions, remotes declared once with validators, saves with a schema and a safe fallback, bots, tests and a canary place. Use to look up how a real game solved one of these problems in an arcade or .io game, a game without characters, or a game around a replicated state store. A case study of another team's game: take single patterns for the person's own game, never the game itself."
metadata:
  version: "1.0.0"
  tags: "roblox-slither, roblox, case-study, roblox-ts, state-store, io-game, open-source, architecture"
  requires: "code-reading"
  example-task: "I want to build an .io-style arena game in Roblox with fifty players and hundreds of pickups. How did an open-source game keep the state in sync?"
  basis: "Source code of github.com/littensy/slither at commit 56545f1 (1 December 2025), MIT License; read in December 2026"
  not-checked: "the code was read, not run; the store slices and client components were sampled, not read in full"
---

# Lessons from Slither

Slither by littensy is a snake arena (25 players per server in its deploy file, 50 in the test place): steer, eat candy, grow, make others run into you. It is small (about 260 TypeScript files) and unusually clean, and it is built in a way most Roblox games are not: there are no characters, no parts and no physics in the game itself. The game is a table of numbers that the server changes twenty times a second, and a 2D picture of that table on every screen.

**Read it for the method, not as a game to remake.** This page reports how another author built one game. Take the pattern that answers the person's question about their own game. Do not rebuild Slither or reuse its snakes, candy, skins, action names or limits. The tick rate, sync interval, object caps and collision factor below are that game's settings, given as facts.

## Tools

roblox-ts compiles TypeScript to Luau. Packages: React for the interface, Reflex as state store, Remo for remotes, `t` for runtime type checks, Lapis for saving, TestEZ for tests. Around it: Rokit for tool versions, Tarmac for uploading images, Mantle for deploying, ESLint. Every one of these has a Luau counterpart; the ideas below do not need TypeScript.

## Layout

```text
src/shared/   constants, store slices (snakes, candy, saves), remotes, serialisation, utilities
src/server/   world/  players/  rewards/  products/  bots/  commands/  store/  test/
src/client/   components/ (world, menu, game, ui …)  store/  stories/
```

Each server feature is a folder with a `services` subfolder and one entry script. Nothing else starts by itself.

## The store is the game

All shared state lives in one store with slices: every snake (head position, angle, wanted angle, body points, score, boosting, skin, dead), every candy, each player's save. State changes only through named actions such as `turnSnake`, `snakeTick`, `playerKilledSnake`.

Replication is one middleware on the server:

- It collects the actions dispatched during a tick and sends them to every client at the end of the tick. Clients run the **same reducers** on the same actions and arrive at the same state.
- Every 60 seconds it sends the **full state** again ("hydrate"). Small differences that crept in are wiped out.
- The first hydrate for a new player contains everything. Later ones leave out the candy, the largest part, to save traffic.
- State is **serialised** to a compact form before it is sent.
- A client must ask to start receiving. Until its interface is ready, it gets nothing.

Clients never send state. They send three wishes: spawn, turn to this angle, boost on or off.

What this buys: one description of the rules (the reducers), shared by server, client, bots and tests; no per-object replication code; late joiners and reconnects handled by the same hydrate. What it costs: everything must fit in a serialisable table, and every action must give the same result on both sides.

## The world loop

A scheduler runs the world at a fixed 20 ticks per second, independent of the frame rate: it adds each frame's time to a counter and runs one tick for every full twentieth of a second in it. The same scheduler gives clients the fraction of the current tick, for smooth drawing between ticks. The tick has three jobs, each started a third of a tick after the last, so that no single frame carries them all:

1. **Snakes:** apply the stored inputs, move every snake, update the grid.
2. **Candy:** remove eaten candy, create new candy up to fixed limits (2,048 normal pieces, 256 dropped, 256 loot).
3. **Collision:** find deaths.

**Inputs are not applied when they arrive.** A turn request is stored per snake; a later request before the next tick replaces it; the tick applies whatever is there. A client that sends a thousand requests per second gains nothing and costs one map write each.

**Collision uses a grid.** Snake segments are entered into a spatial grid. For each living snake, smallest score first, the server asks the grid for the nearest foreign segment within the head's radius plus a margin, and compares the distance with 0.8 times the sum of both radii. Leaving the circular world also kills. Processing the smallest first settles head-on crashes: the smaller snake loses. No part and no touch event is involved.

A profiler middleware wraps every action in a named profiler section outside production, so the cost of each action shows up in the MicroProfiler. A benchmark file measures a full world tick.

## Drawing without a world

The client's world is a tree of React components inside a screen interface: backdrop, candy, snakes, the border, sounds, and a "subject" that moves the view to the player's snake. A snake is a head and a row of body pieces as interface elements, and only snakes on screen are drawn; a grid finds them. Sizes use a scaling unit so that the picture fits phones and monitors. The 3D workspace plays no part.

For a game on a plane this removes whole classes of problems: no streaming, no physics ownership, no character loading, no camera scripts. It also removes what Roblox gives for free, such as visible avatars. Characters still spawn; a small service anchors them, makes them invisible and keeps them owned by the server.

## Remotes declared once

One file lists every remote with its direction, its argument types and a validator:

- `move` takes one number that must lie between -π and π.
- `boost` takes a boolean and is throttled to one call per tick, keeping the last value.
- `setSkin` and `buySkin` take a string.

A call that fails validation never reaches game code. Client and server import the same object, so a remote cannot be misspelled, and its arguments are typed on both ends.

## Saves that fail safely

A player's save is a document with a default and a schema. On join the document is loaded into the store; a subscription writes every change of that player's save back to the document; on leave the document is closed.

If loading fails, the player gets the **default save in memory only**, with no document behind it, and an on-screen notice that Roblox may be having issues with save data. They can play; nothing they do is written; their real save is untouched. If the player has already left when the load finishes, the document is closed at once.

## Around the game

- **Bots** are snakes that the server adds to the store. They live under the same rules as players. A server with three people still feels full, and bots are free load tests.
- **Tests** cover candy, collisions and snakes by dispatching actions to the store and reading the state. Because the rules are pure, no world has to be built.
- **Two environments** from one deploy file: a public canary place named as a development build, and production from the main branch. A constant tells the code which one it runs in.
- **Stories** show interface components alone.

## What to take, what to leave

**Take, when it fits:**

- Rules as pure reducers shared by all sides, with actions batched per tick plus a periodic full sync: when the whole game state fits in one serialisable table.
- A fixed tick with staggered phases, and inputs stored and applied on the tick: for a game the server simulates in steps, not for one that rides on Roblox physics and characters.
- A spatial grid in place of touch events: when many small objects must be tested against each other.
- One declared, validated remote list, and a load failure that cannot write: any game.
- Bots through the player's own interface: when a thin server would feel empty, and for load tests.
- A canary place: for a game with live players and regular updates.

**Think twice:** an interface-drawn world fits flat arcade games, not games that need physics, avatars or 3D space. A single replicated store suits tens of players and thousands of small objects; a large open world needs streaming and per-area interest instead.

## Sources

- [littensy/slither](https://github.com/littensy/slither): `src/shared/remotes.ts`, `src/shared/constants/core.ts`, `src/server/store/middleware/broadcaster.ts`, `src/server/world/constants.ts`, `src/server/world/services/snakes/snake-tick.ts`, `services/collision/collision-tick.ts`, `src/server/players/services/save.ts`, `src/client/components/world/world.tsx`, `mantle.yml`
- [Reflex](https://github.com/littensy/reflex), [Remo](https://github.com/littensy/remo), [Lapis](https://github.com/nezuo/lapis)
