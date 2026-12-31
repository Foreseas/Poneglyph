---
name: lessons-from-roblox-zombie-strike
description: "Learn how the open-source Roblox dungeon shooter Zombie Strike was built: one repository for a hub place and a mission place, a lobby that reserves a server and hands the mission its settings through a data store, dungeons chained from room prefabs, enemy types as small classes over one base, boss attacks run on the client, loot with a pity timer, numbered data migrations and admin tools. Use to look up how a real game solved one of these problems in a lobby-and-mission game, dungeon crawler or co-op shooter. A case study of another team's game: take single patterns for the person's own game, never the game itself."
metadata:
  version: "1.0.0"
  tags: "roblox-zombie-strike, roblox, case-study, dungeon-shooter, lobby-and-mission, open-source, architecture"
  requires: "code-reading"
  example-task: "I want to build a co-op dungeon game with a lobby in Roblox. Show me how a real released game solved the lobby, the mission server and the loot."
  basis: "Source code of github.com/Kampfkarren/zombie-strike at commit 9a3497e (22 July 2020), Mozilla Public License 2.0; read in December 2026"
  not-checked: "the code was read, not run; file contents were sampled, not read in full"
---

# Lessons from Zombie Strike

Zombie Strike is a co-op shooter by Kampfkarren: up to four players form a lobby in a hub, are sent to their own mission server, fight through a row of rooms to a boss and come back with loot. The repository holds about 54,000 lines in 500 Lua and 170 TypeScript files (many of the latter are type declarations). It was a live game with paying players, so it shows the parts that tutorials leave out.

**This is a study of someone else's game, not a template.** Read it to answer a question about the person's own game: take the one pattern that solves their problem and build it with their content. Do not rebuild Zombie Strike or carry over its name, zombies, campaigns, room types, lobby size, rarity table or feature list. Every number below is what this game did, reported as a fact, not a value to use. Do not copy the calls either: the code is from 2019 and 2020 and many of its APIs have successors (see the end).

## One repository, two places

```text
src/hub/        ReplicatedStorage  ServerScriptService  StarterGui  StarterPlayer
src/mission/    the same four services
src/shared/     the same four services, mounted into both places
vendor/         Roact, Rodux, t, TestEZ, Cmdr, DataStore2 as git submodules
hub.project.json   mission.project.json
```

Each place has its own Rojo project file. Both mount `src/shared` next to their own folder, so items, perks, data access, the gun code and the interface components exist once. Lua and roblox-ts are mixed; Lua modules get a `.d.ts` file so that TypeScript can call them.

There is no framework. The hub has 29 small server scripts, one per feature: `TradeHandler`, `CodesHandler`, `DailiesHandler`, `QuestsHandler`, `StoreHandler`, `LobbyHandler`. The list of file names is the feature list of the game.

## From lobby to mission

1. `CreateLobby` is a remote function. Before anything else happens, its argument table is checked against a declared shape: a public flag, plus one of three allowed forms for arena, mission or boss, each with its own limits. A failed check is logged with the player. A lobby has an owner, up to four players, a public flag, a kicked list and a countdown that clients read from a value.
2. `JoinLobby` refuses kicked players, full lobbies and, for private lobbies, players who are not friends of the owner.
3. On play, the server reserves a private server of the mission place. Then it writes the mission's settings (campaign, game mode, difficulty, hardcore flag, member ids) into a data store **under the id of that private server**, and teleports the players.
4. The mission server reads the settings with its own `game.PrivateServerId` as the key, retrying every half second until it succeeds. In Studio it uses a mock table instead.

The settings never travel through the players. A client cannot forge a difficulty or join a mission it was not sent to, because the mission server only believes the data store. The price is one data store write and read per mission.

A module named `Dungeon` exists in both worlds: required on the server it returns the real implementation, on the client a reader of a values folder. Game code calls `Dungeon.GetDungeonData("Difficulty")` on either side.

## Dungeons from rooms

Rooms are prefabs in `ServerStorage`, one folder per campaign, each marked with a type: enemy, treasure, wave, before-boss, boss. The generator clones the start room and then, for the number of rooms the difficulty asks for, picks a random enemy room that is not the same as the last one, and moves it so that its `Back` attachment sits on the previous room's `Front` attachment. When the mission has treasure, a treasure room is placed at the halfway point; a wave-defence room appears with a 40 % chance (never in the tutorial mission), and the before-boss and boss rooms close the chain. Parts tagged `Decor` are removed at random, up to half of them, so that the same room looks different each time.

That is the whole procedural generation: straight chains of hand-built rooms. It was enough for a released game. The pattern is the attachment chain; the room types and the chances are this game's choices.

## Enemies

One base table `Zombie` holds everything common: spawn, humanoid setup, aggro, attack check, death, experience, name tag, and the stat formulas. Each type is a small module that overrides a few hooks (`Wander`, `AfterSpawn`, `ShouldSpawn`, `InitializeAI`, `GetDeathSound`). The fast zombie is 30 lines: it skips wandering and pitches its death sound up. A sniper zombie anchors itself at a tagged spot in the room and replaces the AI with nothing.

- Movement is the simplest that works: `Humanoid:MoveTo` towards the target, repeated when the last move finishes. Aggro is checked every 0.35 seconds.
- The server keeps network ownership of every enemy part. Shadows of enemies are off.
- Stats come from campaign data: `Base * Scale ^ (level - firstLevelOfCampaign)`. The arena mode grows linearly up to a level and exponentially after it.
- Two cleanup objects per enemy: one for things that end at death, one for the whole instance.

## Attacks on players run on the client

Bullets, lasers, falling rocks and boss patterns are drawn and simulated by each player's own client, with a warning shape on the ground first. When the client sees itself hit, it fires a remote, and the server takes the health off through one shared function. That function gives 0.75 seconds of invincibility after a hit, halves damage for players on phones, and for everybody else lowers damage by 7.5 % for each death in the mission, up to five deaths.

Dodging feels exact for everybody, whatever their delay. A cheater can simply not report hits. In a co-op game against the computer the authors accepted that; in a game with player-versus-player or leaderboards you must not.

Player guns work the other way round with a check: the client reports a hit, and the server accepts it only for a shot it has on record, once per pellet, within range, against a living target.

## Loot

In this game rarity is rolled from a five-tier table (40, 35, 17, 7.5 and 0.5 %). The chance for the best tier rises with every mission since the last one, by a formula that reaches certainty at 25 missions: a pity timer. A pet's luck moves weight from the common tier to the two best tiers. The level of an item is rolled between the dungeon's level and the player's, capped at the next dungeon. A full inventory is checked before trades and rewards. The pattern to keep is the pity timer; tiers and percentages belong to each game's own economy.

## Data

All access goes through one function, `Data.GetPlayerData(player, key)`. Defaults come from one "mock player" table, which is also the save in Studio. The save has a version number; migration files `1.lua` to `9.lua` each repair one old mistake and run in order before the first read.

## Interface and operations

- Roact components with a Rodux store per place; the server sends updates by remote into the store. 34 story files show components alone, without starting the game.
- Admin commands (Cmdr), one client and one server file each: give currency, set level, jump to the boss, force a rarity.
- `ProcessReceipt` loops over product modules; each returns a decision or nothing.
- On shutdown the hub tells clients "game update" and teleports them back into the game.
- A player whose client sends no ping within 15 seconds of joining is kicked as a bot. The test game only admits testers of a group.
- Five test files cover perks and one data structure. Most of the game has no tests.

## What to take, what to leave

**Take, when it fits:**

- Shared code mounted into several places: only when the game has more than one place.
- Mission settings keyed by the private server id: when a lobby sends groups to their own server and a forged setting would matter. A game in one place does not need it.
- Chains of hand-built rooms: when runs should differ but the rooms are made by hand. Not for an open world or one fixed level.
- Content as data tables with one scaling formula, and hooks over one base in place of one giant enemy script: from the second or third enemy type on.
- One damage function, migrations with numbers, mock data for Studio: fit almost any game with combat or saves.
- A pity timer: when a rare drop is the goal of repeated runs.
- Admin commands: as soon as reaching a late part of the game by hand takes minutes.

**Leave:** `wait`, `tick`, `:connect`, `SetPrimaryPartCFrame`; `ReserveServer` and `TeleportToPrivateServer` (now `TeleportAsync` with `TeleportOptions`); DataStore2 without session locking (use a library with it); legacy Roact; trusting clients for damage outside co-op.

## Sources

- [Kampfkarren/zombie-strike](https://github.com/Kampfkarren/zombie-strike): `hub.project.json`, `src/hub/ServerScriptService/LobbyHandler.server.lua`, `Libraries/DungeonTeleporter.lua`, `src/mission/ServerScriptService/Libraries/DungeonServer.lua`, `Gamemodes/Standard/init.lua`, `Zombies/Zombie.lua`, `Libraries/GenerateLoot.lua`, `src/shared/ServerScriptService/Data.lua`, `TakeDamage.lua`
- Roblox Creator Docs: [Teleport between places](https://create.roblox.com/docs/projects/teleport)
