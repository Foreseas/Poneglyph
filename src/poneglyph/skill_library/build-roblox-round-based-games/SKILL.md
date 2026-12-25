---
name: build-roblox-round-based-games
description: "Build Roblox games in rounds: phases with a server clock, lobby, map voting, teams and secret roles, late joiners, leaving players, spectating, fair end conditions and cleanup. Use for minigames, murder mystery, hide and seek, battle royale, tag and traitor games."
metadata:
  version: "1.0.0"
  tags: "roblox-rounds, roblox, minigames, lobby, map-voting, roles, spectate"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox round game with lobby, map voting, hidden roles, spectating and rewards."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox round-based games

A round game is a clock with states. Most bugs come from players who leave, join or die at the wrong moment, and from things of the last round that remain.

## Phases

`Intermission → Preparing → Playing → Ending → Intermission`

One server module owns the state. Others ask it or listen to it, nobody else changes it.

```lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- a Configuration in ReplicatedStorage; its attributes reach every client
local state = ReplicatedStorage:WaitForChild("RoundState")

local function setPhase(name: string, duration: number)
	-- Clients work out the remaining time themselves: nothing to send each second,
	-- and players who join late are correct at once.
	state:SetAttribute("Phase", name)
	state:SetAttribute("PhaseEndsAt", workspace:GetServerTimeNow() + duration)
end

local function runRound(round)
	setPhase("Playing", round.duration)
	local deadline = os.clock() + round.duration
	repeat
		task.wait(0.25)
	until os.clock() >= deadline or round:isDecided()
end
```

The client shows `PhaseEndsAt - workspace:GetServerTimeNow()`.

## One round, one object

- Put players, roles, map, connections and timers into a `round` object. At the end one `cleanup()` removes everything. Nothing about a round is global.
- Build the map from a template, wait until it is complete, then move players, then start.
- **Participants are a list fixed at the start**, not `Players:GetPlayers()`. Late joiners watch or play the next round.
- Handle leaving, dying and resetting in the same function `eliminate(player, reason)`. It must do no harm when called twice.
- Wrap the round loop in `xpcall`: after an error clean up and return to the lobby. Otherwise the server stands still until the last player leaves.

## End conditions

Write them as a function without side effects and test the odd cases: all leave, the last two die in the same frame, only one player left, time is over, everybody in a team leaves. Every case needs exactly one result, also "draw".

## Roles and secrets

- Choose roles on the server and send each player **only their own**. What the client receives (attributes, teams, names of tools in the backpack), cheaters can read. A hidden role must not be a replicated attribute.
- Give players who had a special role less weight for the next draw, so that everyone gets a turn.
- After elimination, block chat and hints to living players if secrets matter.

## Lobby and votes

- Short breaks: 15 to 25 seconds. In a new server start with the smallest number at which it is fun, or fill up with bots.
- Voting: three random maps, one changeable vote per player, server counts. In a tie choose at random. Do not offer the last map again.
- The lobby shows what happens in the round, and has something to do: a small obby, a shop, an arena.

## Out does not mean gone

Those eliminated early decide whether the game keeps players. Offer spectating (camera on living participants, next and back), a small task as a ghost, betting without real value, or a quick new round. Keep rounds
short: 2 to 5 minutes, and long ones only when nobody has to wait.

## Rewards

The server pays once per participant in the `Ending` phase: for participation, for result, for contribution. Those who leave early get no win. Show each line of the calculation, then the next goal, then the next round.

## Test

Start a local server with several clients in Studio: join in each phase, leave in each phase, reset at the start, three rounds in a row while watching the number of instances and connections.

## Sources

- Roblox Creator Docs: [Add rounds](https://create.roblox.com/docs/tutorials/curriculums/gameplay-scripting/add-rounds),
  [Battle royale](https://create.roblox.com/docs/resources/battle-royale)
- Clock with an absolute end time: [sounder](https://github.com/MaxQiisagayassrigger/sounder) (MIT). Roles, map votes and corpses:
  [Traitor](https://github.com/Skekdog/Traitor) (MPL-2.0)
