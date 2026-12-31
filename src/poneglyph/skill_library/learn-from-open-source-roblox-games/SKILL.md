---
name: learn-from-open-source-roblox-games
description: "Choose which open-source Roblox game to study for a question and compare how five real games were built: Zombie Strike (lobby and missions), Miner's Haven (factory tycoon), Vesteria (MMORPG), Slither (state store, no characters) and Traitor (round engine with modes). Covers code layout, start-up, remotes, where state lives, saving, who simulates enemies and who detects hits, the patterns that repeat and what is outdated. Use when planning the architecture of a Roblox game or looking for a real example of a system; the games are examples to learn from, not templates to rebuild."
metadata:
  version: "1.0.0"
  tags: "roblox-open-source-games, roblox, case-study, architecture, comparison, game-structure, examples"
  requires: "code-reading"
  example-task: "Before I plan my Roblox game, show me how finished games structured their code and which one is closest to what I want to build."
  basis: "Source code of five public repositories on GitHub, read in December 2026; each game has its own skill with file paths"
  not-checked: "the games were read, not run; large files were sampled, not read in full"
---

# Learn from open-source Roblox games

Tutorials show a system alone. A released game shows what the system looked like after players, updates and mistakes. Five games with public source cover most genres between them. This page says which to open for which question and what they have in common.

**These are other people's games.** Use them to see how a problem was solved, then solve the person's problem in the person's own game. Take the one pattern that answers their question. The genre, names, modes, items, numbers and feature lists of these games are not part of any answer: somebody who asks for a tycoon does not get Miner's Haven.

## Which game for which question

| You want to build or understand | Open | Skill |
| --- | --- | --- |
| a lobby that sends groups to their own server; dungeons from rooms; enemy types; loot with pity; data migrations | Zombie Strike | `lessons-from-roblox-zombie-strike` |
| placing machines on a plot; saving a base; hundreds of moving parts; huge numbers; rebirth | Miner's Haven | `lessons-from-roblox-miners-haven` |
| many monsters in a big world; client-drawn enemies; hit checks by timing; saves across many places | Vesteria | `lessons-from-roblox-vesteria` |
| a fast arena without characters; a replicated state store; a fixed tick; clean roblox-ts | Slither | `lessons-from-roblox-slither` |
| rounds with several modes and hidden roles; content made by others; build scripts | Traitor | `lessons-from-roblox-traitor` |
| any other project | | `read-roblox-game-source-code` |

## Side by side

| | Zombie Strike | Miner's Haven | Vesteria | Slither | Traitor |
| --- | --- | --- | --- | --- | --- |
| Genre | co-op dungeon shooter | factory tycoon | MMORPG | snake arena | social deduction |
| Last commit read | 2020 | 2019 | 2020 | 2025 | 2026 |
| Language | Lua and roblox-ts | Lua | Lua | roblox-ts | typed Luau |
| Licence | MPL 2.0 | Apache 2.0, brand excluded | Apache 2.0 | MIT | MPL 2.0 |
| Code lives in | Rojo, two projects | place file, extract in `src` | Rojo, added to place files | Rojo, all code in files | Rojo, build and serve projects |
| Places | hub and mission | one, plus reserved private islands of the same place | many, one world | one | one, plus a test universe |
| Start-up | many small scripts (29 in the hub, 14 in the mission) | a few very large scripts | one loader, forty managers | one entry script per feature | one ordered list of requires |
| Remotes | many, by name in folders | about thirty remote functions | one event and one function, routed by name | declared in one file with validators | one file per remote, by direction |
| Truth of state | data store wrapper and values | values under the player, `_G` tables | manager modules and values on parts | one state store | round object and typed tables |
| Interface | Roact and Rodux | built in Studio | built in Studio and scripts | React and the store | own interface modules |
| Saving | DataStore2, numbered migrations | own code, slots, legacy stores | own code, every save a new version | Lapis with schema | ProfileService |
| Enemies and objects | full models, server-owned | ore owned by the base owner's client | one server part, body on clients | numbers in the store | players only |
| Who detects hits | client reports, server checks the shot | not applicable | client reports, server checks timing and range | server, spatial grid | not read |
| Tests | 5 files, 34 interface stories | none | none | world rules and a benchmark | none found |

The rows are facts about those games, not settings to copy: a game with one place does not need a second because one of these has two.

## Patterns that repeat

1. **Content is data.** Zombies, monsters, machines, roles, modes, campaigns: each is a table or a model with values, and one engine reads them. Every one of the five does this. It is how a small team ships a hundred enemies.
2. **One door for a kind of thing.** One function to read player data, one to deal damage to a player, one module for money formulas, one place where remotes are declared or routed. The games that lack such doors in some area have their bugs there.
3. **The server owns the rules; the client owns the feel.** All five let the client do something for responsiveness: preview placement, play attacks, detect its own hits, draw monsters, predict a snake. They differ in how much the server re-checks. The co-op games check less than the competitive ones, on purpose.
4. **Cheap server, rich client.** Vesteria's one-part monsters, Miner's Haven's client-owned ore and Slither's table of numbers are the same idea: the server keeps the least that decides the game.
5. **A load that fails must not save.** Miner's Haven tags the player and refuses to save; Slither plays on a throw-away default. Both protect the real save from being overwritten by empty data.
6. **Old formats never die.** Migration files, legacy stores read on load, compensation for retired passes inside the save routine. Version your save from the first day.
7. **Studio is a mock.** Mock dungeon settings, mock player data, a mock private server id, a constant that knows the test place. A game that only runs when published is slow to work on.
8. **Operations are features.** Admin commands, soft shutdown, block-new-rounds, bot checks, canary places, analytics. They appear in every game that lived long.
9. **The long tail is half the code.** Daily rewards, codes, events, tutorials, settings, console support, friends' permissions. Plan where they will go.

## When a pattern does not fit

- Content as data pays off from the second or third thing of a kind. One boss or one map can be plain code.
- One-part enemies, client-owned physics and a state store answer load problems. A game with a dozen enemies or objects does not have them yet; full server models are simpler.
- The lighter server checks of the co-op games are safe only where cheating hurts nobody else. With player-versus-player, trading or leaderboards, the server decides.
- Admin tools, soft shutdown and canary places belong to a game with live players. A prototype does not need them.
- The long tail is what these games grew over years. Leave room for it in the save and the folders; build none of it before it is asked for.

## Where they differ, and what that tells you

- **Framework or not.** None of the five uses a large framework. Three wire modules by hand, one has a loader, one an ordered list. Structure came from discipline and folder names.
- **Typed or not.** The two newest are fully typed (TypeScript, strict Luau) and are the two that are easy to read. The older three show how far a team gets without types, and what it costs: large files, string names, `_G`.
- **Tests.** Only the game whose rules are pure functions of state has real tests of its rules. If you want tests, design the rules so that they can run without a world.
- **Scripts inside models or code in files.** Miner's Haven puts behaviour into each machine. The others keep code in files and attach it to models by name, tag or id. The first is quick to build in Studio and hard to change later across hundreds of models.

## How to use these games

- Start from the question, not the game. Read the matching skill, then open only the files it names.
- Take structure and decisions. Look up every API call before you reuse it; three of the five are from 2019 and 2020 and use calls that have successors.
- Respect the licences. Code may be reused under their terms; names, art and the games themselves are not yours. Do not rebuild one of these games.
- A mistake in a shipped game is still a mistake. Unordered start-up, commented-out checks and clients trusted with damage are in there too. Each skill names them.

## Sources

- [Kampfkarren/zombie-strike](https://github.com/Kampfkarren/zombie-strike) (commit 9a3497e)
- [berezaa/minershaven](https://github.com/berezaa/minershaven) (commit d5c8b41)
- [Vesteria/Vesteria](https://github.com/Vesteria/Vesteria) (commit d99de18)
- [littensy/slither](https://github.com/littensy/slither) (commit 56545f1)
- [Skekdog/Traitor](https://github.com/Skekdog/Traitor) (commit af1798d)
