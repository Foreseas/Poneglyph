---
name: lessons-from-roblox-traitor
description: "Learn how the open-source Roblox social deduction game Traitor was built: game modes and roles as typed data tables over one round engine, hooks instead of special cases, a round object with timed phases and a map vote, one ordered start-up list, a public API layer that custom maps and modes use, remotes as files split by direction, one config file for all ids, and build scripts in Lune. Use to look up how a real game solved one of these problems in a round-based game with several modes, hidden roles or content made by others. A case study of another team's game: take single patterns for the person's own game, never the game itself."
metadata:
  version: "1.0.0"
  tags: "roblox-traitor, roblox, case-study, social-deduction, game-modes, round-engine, open-source, architecture"
  requires: "code-reading"
  example-task: "My Roblox round game has three modes and the round script is full of if-statements per mode. How did a real game keep modes apart?"
  basis: "Source code of github.com/Skekdog/Traitor at commit af1798d (2 December 2026), Mozilla Public License 2.0; read in December 2026"
  not-checked: "the code was read, not run; the round engine lives in a separate submodule (RoundRule) that was not read"
---

# Lessons from Traitor

Traitor by Skekdog is a hidden-role game: a few traitors among innocents and a detective, with guns, bodies to inspect and a round timer. It has been in development since 2022, is written in strictly typed Luau (about 450 files) and is current: it uses `task`, tags, unreliable remotes and typed tables throughout. Its author calls the code a fair model for a game of this kind. The interesting part is how one engine carries six different game modes and content made by players.

**A study of another author's game.** Use it to see how one engine can carry several modes, then apply that to the modes the person wants. Do not rebuild Traitor: its roles, mode names, items, timings and maps are examples of filled-in tables, not content for another game. The code sample is that game's own file, shown to make the shape visible.

## Layout

```text
Source/Server/     start-up list, round handler, player data, combat, chat, voice, server browser
Source/Shared/     client code and code for both sides; GameDefinition/ holds modes, items, interactables
Source/API/        the public surface that modes, items and custom maps are written against
Remotes/           ClientServer/ and ServerClient/, one small file per remote
Services/          properties of Lighting, Players, SoundService, TextChatService … as files
config.luau        every id and switch in one typed table
Lune/              build and publish scripts
```

- Two Rojo projects: one to **serve** into Studio while developing, one to **build** the place file, plus a third for the source map of the language server.
- `config.luau` names universes, places, badges, game passes, admins and uploaded asset ids. A fork changes this one file. Nothing else in the code holds an id.
- The start-up script is forty lines of `require`, in order. Each module sets itself up when required. The order is visible and deliberate.
- Each remote is a file in `ClientServer` or `ServerClient`. The direction is in the path, so a review can see at once what a client may send.

## A game mode is a table

`GameDefinition/Gamemodes` holds Traitor, Elimination, Flood Escape, Framed, Infection and Prop Hunt. Each returns one typed `GamemodeDefinition`:

```lua
local gamemode: Types.GamemodeDefinition = {
	Name = "Traitor",
	MinimumPlayers = 1,
	Duration = function(_, numParticipants: number)
		return 120 + 10 * numParticipants
	end,
	Roles = roles,
	AssignRoles = assignRoles,
	TimeoutVictor = function(round)
		return round:GetRoleFromRoleName("Innocent")
	end,
	EnableFriendlyFire = true,
	EnableKarma = true,
	StartingItems = { Items.Crowbar, Items["Magneto Stick"] },
	OnDeath = onDeath,
}
```

(Shortened from the game's own file. The values are that game's; another game fills the same slots with its own roles, items and times.) What a mode decides: how long a round lasts for a given number of players, which roles exist and how they are dealt, who wins on timeout, which items and ammunition can appear, what happens on death and when a body is identified, the music at the end.

A **role** is a table too: name, colour, sound, which side it belongs to, which other roles it sees revealed or highlighted, starting credits, the shop it may buy from, and flags such as "may take credits from bodies". The traitor's knowledge of the other traitors is a line of data, not code in the interface.

A mode can be only data plus one function. Flood Escape defines two roles and an `OnStart` that creates a rising water part.

## One round, many hooks

The server keeps one `Round` object, built from the chosen mode. The round handler owns the sequence: intermission with a map vote, then playing, then highlights, then the next round. `SetPhase(name, seconds, callback)` starts a phase with its timer and calls back when it ends.

The engine never asks "is this the Infection mode?". It calls hooks, and a mode or a system may answer:

- `OnPhaseChanged`, `OnRoleAssigned`, `OnCharacterAdded`, `OnDeath`, `OnItemDropped`
- `BeforeDamageParticipant` and `BeforeDamageProp` return a boolean: any listener can forbid the damage.

The handler passes each hook on to a list of listeners. Clearing team chat, the push on a body and the "you were killed by" message hang on these hooks; they are not written into the round logic.

Small switches for operating the game sit in the same module: force a map or a mode for testing, and **block new rounds** so that a server can end cleanly before an update. Maps are checked for a valid structure before they are offered in the vote, so one broken map cannot stop the server.

## An API for content by others

Modes, items and maps do not reach into the engine. They import from `Source/API`: get the round, get a participant, deal damage with a damage source, play audio, make an item or a prop, show interface, create a radar point. The author's own modes use this layer too, which keeps it honest.

On top of it:

- a separate test universe ("Labs") where custom maps and modes run in private servers without saving;
- a Studio plugin, documentation and an upload service in side repositories;
- a build script that generates type stubs of the API so that custom content gets autocompletion.

If players or team mates should add content, this is the shape: a narrow, typed surface, used by your own content first.

## Tooling

- Tool versions pinned with Rokit (Rojo and Lune).
- `lune run Dev` opens a small command suite: build, publish, upload default assets, update collision groups, generate the type stubs. Secrets come from a `.env` file that is not in the repository.
- A custom lint rule next to the standard ones.
- The readme records an experiment: a branch that moves the game to the Character Controller Library, not merged because of engine bugs that are linked there. Read it before betting a live game on a beta system.

## What to take, what to leave

**Take, when it fits:**

- Modes and roles as typed tables, with hooks and a veto for damage: when the game has, or will soon have, several modes.
- Durations as functions of player count, and phases with one timer owner: any round-based game.
- Map validation before the vote: when maps come from several people.
- Block-new-rounds: for a game with live servers and updates.
- A public API that the game's own content uses: only when other people will add content.
- Remotes sorted by direction, one config file for ids, an ordered start-up list: any project.

**Think twice:** an engine this general pays off from the third mode on. For one mode it is too much. The start-up list must be kept in order by hand, and a module that does work when required is harder to test than one with an explicit start function.

**Do not take the game.** It follows a well-known game mode from another platform, and its name, maps and art belong to its author. Take the engine ideas and make your own game with them.

## Sources

- [Skekdog/Traitor](https://github.com/Skekdog/Traitor): `README.md`, `config.luau`, `Source/Server/Initialise.server.luau`, `Source/Server/RoundHandler.luau`, `Source/Shared/GameDefinition/Gamemodes/Traitor.luau`, `Gamemodes/FloodEscape.luau`, `Source/API/`, `Remotes/`, `Lune/DevSuite/`
- Roblox Creator Docs: [Character Controller Library](https://create.roblox.com/docs/characters/character-controller-library)
