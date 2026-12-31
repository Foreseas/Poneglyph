---
name: lessons-from-roblox-vesteria
description: "Learn how the open-source Roblox MMORPG Vesteria was built: one loader that starts forty manager modules, all remotes routed through one named channel, monsters as a single server part with a state machine while clients draw the model and animation, hits requested by the client and checked against attack timing, monsters and items as data tables, saves kept as versions and handed over when teleporting between places. Use to look up how a real game solved one of these problems in a large RPG, an open world over several places or with many enemies at once. A case study of another team's game: take single patterns for the person's own game, never the game itself."
metadata:
  version: "1.0.0"
  tags: "roblox-vesteria, roblox, case-study, mmorpg, entity-rendering, monsters, open-source, architecture"
  requires: "code-reading"
  example-task: "My Roblox RPG lags with 150 monsters as full models. How did a real MMORPG on Roblox handle monsters, hits and saving across many places?"
  basis: "Source code of github.com/Vesteria/Vesteria at commit d99de18 (28 October 2020), Apache License 2.0; read in December 2026"
  not-checked: "the code was read, not run; the largest files were searched and sampled, not read in full; maps and models are in the place files and were not seen"
---

# Lessons from Vesteria

Vesteria is a fantasy MMORPG on Roblox, started by berezaa, sk3let0n and Polymorphic: a world of many places, classes, abilities, monsters, guilds, parties, trading and professions. The published code is about 82,000 lines of Lua. Its readme says openly that the code went through several global refactors that "hackily" tried to save it. Read it as the record of a big live game, not as clean code. Three of its ideas are worth the trip.

**This is a report on another team's game.** Use it when the person's own game has one of the problems below, and take that one answer. Do not rebuild Vesteria: its world, classes, monsters, professions, module names and list of managers are not a plan for anybody else's RPG. Rates and line counts are quoted as facts about this code, not as targets.

## Start-up: one script, forty managers

One server script requires every module in two folders and then calls `init(modules)` on each one that has it. Every feature is a `manager_*` module: player (4,524 lines), monster (2,185), damage (1,748), guild, party, trade, quest, item, pet, fishing, crafting, teleport, product and more. Each receives the table of all modules and takes what it needs from it. New modules that appear later are required and started too.

Two things to learn from the details:

- The **shape** is right and still common: no script requires another by path, all features start in one place, and a feature is a file.
- The **order** is not controlled. Modules carry a `priority` number, but the loader sorts a dictionary, where sorting has no effect, and then walks it in no fixed order. A module that needs another one during `init` works by luck. If you build this, start modules from an ordered list, or split into "create" and "start" phases.

## One channel for all remotes

The game has one remote event (`signal`) and one remote function (`playerRequest`). The first argument is the name of the request. A network module creates a bindable on the server for every name that a manager registers, and the channel forwards to it. A request with a name that was never registered cannot come from the real client, so the player is banned for a day (in Studio it raises an error instead).

Gains: one place to log, count and throttle everything; a typo fails loudly. Costs: names are strings without types, and every message carries its name. Today a remote library with declared, typed remotes gives the same control with less risk; the unknown-name trap is still a cheap idea.

## Monsters: a box on the server, a body on the client

This is the technique the game is known for.

- On the server a monster is **one invisible part**, the "manifest", with movers for velocity and rotation and a handful of values: `state`, `stateData` (a JSON string), target, health, entity type and id. The server keeps network ownership. There is no humanoid, no model and no animation on the server.
- Each monster has a **state machine**. A default set of states (sleeping, idling, roaming, following, attack-ready, attacking, dead and a few more) can be overridden per monster type. Each state has a step function that returns the name of the next state. Monsters start asleep. A loop steps the machines five times a second; a second loop fills spawn regions (parts, weighted by their area) on a cycle that runs twice as fast at night.
- Each client runs an **entity renderer** (2,759 lines). When a manifest appears near the player, the client clones the visible model for that monster type, attaches it to the manifest, and plays animations and effects whenever `state` changes. It builds name tags, health bars and damage numbers too. A loop compares each manifest's distance to the camera; far entities are not drawn at all, except those marked as always rendered, such as giant monsters.
- Players are drawn the same way: the server character is a hitbox with an appearance value, and every client assembles the visible character with its equipment.

The server pays for one part per monster. Models, animation, particles and interface cost only the clients that stand near. Monster behaviour stays fully on the server. The price is a large client program and a strict rule: everything a client needs to draw must be in a replicated value.

## Monsters and items are tables

A monster type is a module of data: level, speed, attack range and speed, health, damage, defence, experience and gold, a list of loot with chances, the hit shapes of its attacks (which body part, sphere or box, radius, offset) and named variations such as a larger, recoloured version with multipliers for health, loot and experience. Status effects, perks, quests and professions are lookup folders of the same kind. A designer adds a monster by adding a file and a model.

## Hits: the client asks, the server judges

The client detects hits, because it has the animated models. It sends "I hit this hitbox at this position with this weapon or ability". The server then decides by source:

- **Weapon:** it knows which attack animation the player announced and when. A hit is accepted only inside the time window of that animation, with the length divided by the player's attack speed.
- **Ability:** the target must be inside the ability's radius or range from its stats.
- **Monster:** the client reports that a monster's attack hit its own character.
- Always: may this player damage this target at all (party, guild, player-versus-player zones).

Damage numbers are computed on the server from server-side stats. The client chooses the target and the moment, within limits. It is a workable middle between exact server hit detection, which is costly with client-drawn bodies, and blind trust.

## Saves as versions

- Each player has their own scoped data stores. Every save is written under a **new key**, its timestamp or version number, and an ordered data store records the newest one. Old saves stay.
- Loading asks the ordered store for the newest version and reads that key. Missing fields are filled from defaults.
- Because old versions exist, support can load "the newest save older than this time" for one player. Roll-backs for one player are a function call.
- A global version number in the code switches every player to a fresh set of stores: a wipe, or a return to an earlier season, without deleting anything.

Roblox now keeps versions of data store keys by itself, so new games do not need to build this. The idea to keep: a save is never overwritten in a way that cannot be undone.

## Moving between places

The world is many places. Before a teleport the server saves the player and gets the timestamp of that save. The timestamp, the save slot, the place the player comes from and party information go into the teleport data. Parties travel together. Mirror worlds are reserved servers whose access codes are kept in a data store per destination.

The arrival side was meant to refuse data older than the announced timestamp; in this version that check is commented out. The intent is the lesson: **a destination server must not load a save that is older than the one the source server just wrote.** With session locking in a current data library this problem is solved for you.

## What to take, what to leave

**Take, when it fits:**

- Features as modules started in one place, in a controlled order: any game past a few scripts.
- The unknown-request trap: cheap wherever remotes are routed by name.
- Server entities as light parts with replicated state and client-side bodies: when many enemies in a big world cost too much as full models. It needs a large client renderer, so for a few dozen enemies full server models are the simpler choice.
- State machines with defaults and overrides, and monsters as data files with hit shapes and variations: from a handful of enemy types on.
- Attack windows as hit validation: when clients draw the bodies and so must report hits. Where the server has the models, it can check hits itself.
- Saves that can be rolled back: keep the idea; the platform's own key versions now do the work.

**Leave:** unordered start-up; body movers (`BodyVelocity`, `BodyGyro`) in favour of current constraints; `wait` loops; `ReserveServer` and `TeleportPartyAsync`; a forked copy of the old chat; managers of several thousand lines.

## Sources

- [Vesteria/Vesteria](https://github.com/Vesteria/Vesteria): `readme.md`, `src/ServerScriptService/server.server.lua`, `contents/manager_network.lua`, `manager_monster.lua`, `manager_damage.lua`, `datastoreInterface.lua`, `manager_teleport.lua`, `src/ReplicatedStorage/monsterLookup/Shroom.lua`, `src/StarterPlayer/StarterPlayerScripts/contents/entityRenderer.lua`
- Roblox Creator Docs: [Data store versioning](https://create.roblox.com/docs/cloud-services/data-stores/versioning-listing-and-caching)
