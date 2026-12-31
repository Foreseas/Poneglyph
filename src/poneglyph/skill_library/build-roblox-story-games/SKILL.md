---
name: build-roblox-story-games
description: "Build a Roblox story game that a group plays from start to end: lobby with seats that send a party to its own server, chapters as a sequence of scenes run by the server, scripted events, narration and choices, deaths and revives, endings and badges, and reasons to replay. Use for co-op story, camping-style adventures, chapter games and linear campaigns."
metadata:
  version: "1.0.0"
  tags: "roblox-story-game, roblox, chapters, co-op-story, narrative, scripted-events, campaign"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox co-op story game where up to 8 players board a bus in the lobby and play through five scenes with a monster."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game design practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox story games

A story game is a ride for a small group: everybody boards together, things happen to them in order, some survive, and at the end they want to see the other ending. It is usually short (10 to 25 minutes is common) and made to be played again with friends.

**The story is the person's.** Plot, setting, characters, the number and names of scenes, the kind of danger and the endings come from their request. This page gives the machinery that runs any such story and questions to settle with them; it holds no plot to reuse. If they gave only a premise, propose a short scene list for that premise and have it confirmed before you build. Lobby pads, votes, revives, badges and a currency are parts to add when asked for, not a checklist.

## Shape

1. **Lobby place:** players gather, step into a vehicle or onto a pad with seats, a countdown runs.
2. **Teleport** of that group to a reserved server of the story place.
3. **Story place:** scenes in sequence. A rhythm that works is calm, task, danger, calm, bigger danger, finale; what happens in each beat is the person's story.
4. **End:** result screen, rewards if the game has them, back to the lobby.

Because each group has its own server, the server script can drive everything like a film director.

## The lobby

- One or several pads, each with a player limit and a visible countdown. A pad with fewer players than needed waits; a full one leaves early.
- Group friends: let a party fill a pad together.
- On departure: make `TeleportOptions`, set `ReservedServerId` to a new id from `HttpService:GenerateGUID(false)`, put the chosen chapter and difficulty in with `SetTeleportData`, and call `TeleportService:TeleportAsync(placeId, riders, options)` once with all riders. `ReserveServerAsync` from older examples is deprecated.
- Save lobby data before the teleport. Show a loading picture that fits the story.

## Scenes as a list

```lua
-- Story place, server
-- Placeholder scene names: one entry per scene of this game's own story.
local Scenes = {
	{ name = "Opening", run = require(script.Scenes.Opening) },
	{ name = "FirstTask", run = require(script.Scenes.FirstTask) },
	{ name = "FirstDanger", run = require(script.Scenes.FirstDanger) },
	{ name = "Finale", run = require(script.Scenes.Finale) },
}

local function alivePlayers(): { Player }
	local list = {}
	for _, player in game:GetService("Players"):GetPlayers() do
		if player:GetAttribute("Alive") then
			table.insert(list, player)
		end
	end
	return list
end

local function play()
	for index, scene in Scenes do
		workspace:SetAttribute("Scene", scene.name)
		local ok, problem = pcall(scene.run, alivePlayers)
		if not ok then
			warn(`Scene {scene.name} failed: {problem}`)
		end
		if #alivePlayers() == 0 then
			return "Lost", index
		end
	end
	return "Won", #Scenes
end
```

Each scene is a function that yields until it is over: narrate, move players, wait for a task or a timer, spawn the danger, clean up. A failed scene must not end the whole ride, hence the `pcall`.

- Every wait has a time limit. A scene that waits for "all players at the door" also continues after a set time (40 seconds, for example) and moves stragglers. One idle player must not hold the others.
- The scene name as an attribute lets clients change music, light and interface without remotes.
- Players who leave are removed from every wait. Players who join late (rare with reserved servers) spectate.

## Telling the story

- Narration in short lines at the top or bottom, typed out, a few seconds each. A character's voice in text ("Guide: We are almost there") reads better than a narrator.
- Show, then tell. Let players hear or see the threat before a line names it.
- Give players small jobs between events that belong to the scene: fetch something, find something, hold a position, vote on the way. Jobs keep hands busy while the mood builds.
- Choices by majority vote with a timer, with two branches that meet again later. Each branch is a reason to replay.
- Light, sound and silence do most of the work. A scene with no music after loud ones is tense by itself.

## Danger and death

For a story with danger; a calm story skips this.

- Danger must be fair: announced, with a way to survive that players can find.
- Deaths thin the group over the story. A dead player becomes a spectator, or a ghost who can still watch and chat. Do not send them to the lobby at once; they want to see how it ends with their friends.
- Revives as a limited resource (an item, one per run) or as a developer product. A paid revive must never be needed to finish.
- The finale should be winnable by a small rest of the group.
- Scale difficulty by group size: more enemies or less time for a full group than for two.

## Endings and rewards

- More than one ending is the main reason to replay: at least a good and a bad one. A secret one for curious groups is an option.
- Badges for endings and for feats, if the person wants badges. Which feats depends on the story: nobody died, everything found, finished on hard.
- A soft currency for finishing, if the game has a lobby shop: cosmetics, items for the next run or new chapters.
- The result screen names who made it; a funny statistic is a cheap extra.

## Replay and growth

Options for a game that should be played more than once:

- Small random parts: which path, where a needed object lies, whom the danger picks first.
- A hard mode with changed events.
- New chapters as the main updates; each chapter a pad in the lobby. A later chapter can unlock by finishing the one before.
- Items that carry over between runs give the currency a meaning.

## Technical notes

- Everything that decides the story runs on the server: timers, doors, enemies, votes.
- Clients do camera moves, sounds and effects, started by the scene attribute or a remote.
- Build each scene as a model that is enabled when needed, to keep the server light.
- Test with one player, with the full number, with a player who stands still for the whole ride, and with everybody dying in an early scene.

## Sources

- Roblox Creator Docs: [Teleport between places](https://create.roblox.com/docs/projects/teleport),
  [Teleport to private servers](https://create.roblox.com/docs/projects/teleport-private-servers),
  [Badges](https://create.roblox.com/docs/production/publishing/badges),
  [Event Sequencer](https://create.roblox.com/docs/resources/modules/event-sequencer),
  [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox)
