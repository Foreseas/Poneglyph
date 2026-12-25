---
name: build-roblox-survival-games
description: "Build a Roblox survival game: hunger, thirst and temperature without annoyance, resource nodes, crafting, building, day and night pressure, loot bags on death, spawning in groups and saving bases. Use for open-world survival, crafting and \"last nights\" games."
metadata:
  version: "1.0.0"
  tags: "roblox-survival, roblox, hunger, crafting, gathering, base-building, day-night"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox survival game with hunger, gathering, crafting, day and night and loot on death."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox survival games

Survival works when needs force **decisions**: go farther now or be home before dark? If hunger is only a bar that has to be clicked away, leave it out.

## The day as a loop

`Gather by day → prepare in the evening → defend or hide at night → repair and go farther in the morning`

A day of 5 to 10 minutes fits a session. Every night asks for a little more, every day shows a new place. Set the goal early: 20 nights, a rescue, a boss.

## Needs

- Two or three values are enough. Each one leads to a different place: food in the forest, water at the river, warmth at the fire.
- Effects come in steps: slower healing, then slower running, finally damage. Never dead at once.
- Fast recovery and slow loss, for example 15 minutes from full to empty.
- Calculate them in one loop on the server and replicate as player attributes. Temporary effects are entries with a source and an end time:

```lua
local STATS = {
	Hunger = { max = 100, perSecond = -0.11 },
	Thirst = { max = 100, perSecond = -0.15 },
}

-- modifiers[player][stat][source] = { perSecond = number, endsAt = number }
local function tick(player: Player, dt: number, modifiers)
	for name, stat in STATS do
		local rate = stat.perSecond
		for source, modifier in modifiers[player][name] do
			if os.clock() >= modifier.endsAt then
				modifiers[player][name][source] = nil
			else
				rate += modifier.perSecond
			end
		end
		local value = player:GetAttribute(name) or stat.max
		player:SetAttribute(name, math.clamp(value + rate * dt, 0, stat.max))
	end
end
```

One tick per second is plenty. Being poisoned, warm at the fire or sprinting are then just more entries.

## Gathering and crafting

- Resource nodes are models with a tag and data (kind, amount, tool, time to return). The server checks distance, tool and pace, then reduces the amount.
- Each tool opens the next material. Show what can be made now, what is missing and where to find it.
- Crafting is a table from inputs to outputs. The server checks and removes ingredients and gives the result in one step without a yield, after checking the space.
- Many small wood items lying around cost performance. Combine them into one with a number, and let them disappear after some minutes.

## Building

Grid or snap points; the client shows the ghost, the server checks place, distance, overlap, price and limit. Save blocks as short entries (type, position relative to the base, rotation), not as models. Set a limit for each base from the start.
Decide who may build, open and destroy, and protect bases of players who are offline.

## Death

Losing everything makes new players leave, losing nothing takes the tension. A good middle: worn equipment stays, the rest falls into a bag that shows its place and time. If the bag cannot take something, leave it there instead of deleting it.
Friends can help up within some seconds.

## Enemies

Spawn in groups at the edge of sight, never in front of the player, never in the base. Limit the number per player and per server, and remove those far from everybody. Night brings different enemies, not only more. Light, walls and noise influence them,
so that preparation counts.

## Playing together

Shared goal, shared storage with rights, different professions, trading. Adjust difficulty to the number of players nearby. In open player combat, a safe area and protection for beginners are essential.

## Test

Twenty minutes without explanation: do they survive the first night, and do they know why they died? Then a full server with large bases, death while crafting, leaving with a full bag, somebody else opening the bag at the same time.

## Sources

- Attributes for needs, modifiers with a source, loot bags, trading, mobs: [SurvivorCore](https://github.com/TemujinCalidius/SurvivorCore) (MIT)
- Roblox Creator Docs: [Plant reference project](https://create.roblox.com/docs/resources/plant-reference-project),
  [Attributes](https://create.roblox.com/docs/studio/properties)
