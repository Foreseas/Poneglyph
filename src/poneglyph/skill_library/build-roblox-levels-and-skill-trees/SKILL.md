---
name: build-roblox-levels-and-skill-trees
description: "Build experience points, levels, stat points and skill trees in Roblox: an XP curve planned in minutes per level, level-ups that handle several levels at once, sources of XP, unlocks by level, skill trees as data with requirements, server checks, respec, saving and display. Use for RPG progression, class and talent systems and levels that come too fast or too slow."
metadata:
  version: "1.0.0"
  tags: "roblox-levels, roblox, experience-points, xp-curve, skill-tree, stat-points, talents, progression"
  requires: "code-reading, code-editing"
  example-task: "Add levels with XP and a skill tree with three branches to my Roblox RPG."
  basis: "General game design practice; Roblox Creator Docs (state of 2026-12-31) for the engine parts"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox levels and skill trees

A level is a promise: play some more and you get something new. Plan the time first and derive the numbers from it.

Level cap, pace, stats and skills come from the person's request and the game's existing progression. The names and numbers below are placeholders. Build only what was asked for: a game that wants levels does not need stat points or a skill tree.

## The curve

Decide how long each level should take, then work backwards. A common shape, to be fitted to the length of this game:

| Levels | Time per level | Purpose |
| --- | --- | --- |
| 1 to 5 | 1 to 3 minutes | first session: several level-ups, the system explains itself |
| 6 to 20 | 5 to 15 minutes | each level unlocks or improves something visible |
| 21 and up | 20 to 60 minutes | long goals; add other progress beside the level |

```lua
-- Shared module
local Levels = {}

-- example values; derive them from the planned time per level
local BASE = 100
local EXPONENT = 1.6
Levels.MAX = 100

function Levels.xpForNext(level: number): number
	return math.floor(BASE * level ^ EXPONENT)
end

-- returns the new level, the remaining xp and how many levels were gained
function Levels.add(level: number, xp: number, amount: number): (number, number, number)
	local gained = 0
	xp += amount
	while level < Levels.MAX and xp >= Levels.xpForNext(level) do
		xp -= Levels.xpForNext(level)
		level += 1
		gained += 1
	end
	if level >= Levels.MAX then
		xp = 0
	end
	return level, xp, gained
end

return Levels
```

- Check the curve in a table before building: XP per minute at each stage divided into `xpForNext` gives the minutes. If level 30 needs four hours, change the exponent, not the players.
- The loop matters. One big reward can cross several levels; an `if` loses the rest.
- Store level and XP in the save. Never store only total XP and a formula you might change later, or store both and decide which one rules.

## Sources of XP

- The main action gives most of it. Quests and first-time events give lumps.
- Higher zones give more, so that moving on is the best choice. XP from enemies far below the player's level shrinks or stops, otherwise farming the first zone forever is optimal.
- Group play: everyone who took part gets full or nearly full XP. Splitting punishes playing together.
- All XP is given by the server from its own events. No remote says "add 50 XP".

## What a level gives

A level-up with nothing behind it is a number. Tie to levels: new zones and gear, a stat or skill point, a new ability slot, a title or look. Show the next unlock beside the XP bar ("Level 12: double jump").

Celebrate on the client: sound, burst, the bar filling and wrapping, and a short list of what is new. If several levels were gained, play one celebration with the final level.

## Stat points

- Few stats that each change how you play, for example strength, health, speed, luck. Ten stats that all mean "more damage" are noise.
- Final value = base by level + points × value per point + gear. Compute it in one function on the server and apply the result; do not add and subtract piecemeal.
- Limit points per stat or use rising costs, so that one stat cannot break the game.

## Skill trees as data

```lua
-- placeholder nodes: they show the format (branch, cost, ranks, requirements)
return {
	SkillA = { branch = "BranchA", cost = 1, maxRank = 3, requires = {} },
	SkillB = { branch = "BranchA", cost = 1, maxRank = 1, requires = { SkillA = 2 } },
	SkillC = { branch = "BranchA", cost = 3, maxRank = 1, requires = { SkillB = 1 }, minLevel = 20 },
}
```

Buying a rank on the server: the node exists, the rank is below the maximum, the level is high enough, every requirement has its rank, enough points. Then subtract the points and raise the rank in one step, and recompute the player's abilities from the whole tree.

- The save holds `{ nodeName = rank }` and the unspent points. Abilities and bonuses are derived when loading.
- If you change the tree later, load old saves safely: drop unknown nodes and give their points back.
- Respec: for example free at low levels, a rising soft-currency cost later. Players who cannot undo a mistake stop experimenting.
- A few branches with a clear identity each (for example damage, defence, support) are easier to read than one web. Let players reach about two thirds of all nodes at the top level, so choices stay choices.

## Display

- The XP bar is best kept visible during play. It moves on every gain, even a small one.
- In the tree show three states: owned, available now, locked with the reason.
- The level above the head helps group play; keep it small.

## Sources

- Roblox Creator Docs: [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox),
  [Data stores](https://create.roblox.com/docs/cloud-services/data-stores)
