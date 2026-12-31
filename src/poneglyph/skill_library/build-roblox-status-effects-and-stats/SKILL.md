---
name: build-roblox-status-effects-and-stats
description: "Build buffs, debuffs and character stats in Roblox: final values computed from a base and a list of modifiers instead of edited in place, durations and stacking rules, damage over time from one scheduler, stuns and slows with limits, cleanup on death, and showing effects as icons. Use for potions, boosts, poison, burn, slow, shields and speed that stays changed forever."
metadata:
  version: "1.0.0"
  tags: "roblox-status-effects, roblox, buffs, debuffs, stat-modifiers, damage-over-time, stun, boosts"
  requires: "code-reading, code-editing"
  example-task: "Add a speed potion and a slow effect to my Roblox game; right now players sometimes keep the boosted speed forever."
  basis: "General game development practice; Roblox Creator Docs (state of 2026-12-31) for the engine parts"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox status effects and stats

The classic bug: a potion sets `WalkSpeed = 24` and five seconds later sets it back to 16. Two potions, a slow from an enemy or a death in between, and the player keeps the wrong speed. The fix is one rule: **never edit a stat in place; compute it from its modifiers.**

## Base plus modifiers

```lua
-- Server module
local Stats = {}

export type Modifier = { stat: string, add: number?, mul: number?, expires: number? }

local base: { [Player]: { [string]: number } } = {}
local modifiers: { [Player]: { [string]: Modifier } } = {}

function Stats.value(player: Player, stat: string): number
	local add, mul = 0, 1
	for _, modifier in modifiers[player] or {} do
		if modifier.stat == stat then
			add += modifier.add or 0
			mul *= modifier.mul or 1
		end
	end
	return ((base[player] and base[player][stat] or 0) + add) * mul
end

local function apply(player: Player, stat: string)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if stat == "WalkSpeed" and humanoid then
		humanoid.WalkSpeed = Stats.value(player, stat)
	end
	player:SetAttribute(stat, Stats.value(player, stat)) -- for the interface
end

function Stats.setBase(player: Player, stat: string, value: number)
	base[player] = base[player] or {}
	base[player][stat] = value
	apply(player, stat)
end

-- id says where the modifier comes from, for example "SpeedPotion" or "Frost:1234"
function Stats.addModifier(player: Player, id: string, modifier: Modifier, duration: number?)
	modifiers[player] = modifiers[player] or {}
	modifier.expires = if duration then os.clock() + duration else nil
	modifiers[player][id] = modifier
	apply(player, modifier.stat)
end

function Stats.removeModifier(player: Player, id: string)
	local list = modifiers[player]
	local modifier = list and list[id]
	if modifier then
		list[id] = nil
		apply(player, modifier.stat)
	end
end

function Stats.clear(player: Player)
	base[player] = nil
	modifiers[player] = nil
end

return Stats
```

The module knows no effect by name. Which stats and effects exist, how strong they are and how long they last come from the person's request and the game's own definitions.

A single loop removes expired modifiers, for example every 0.1 seconds over all players. No `task.delay` per effect that might fire after the player died or left.

Because each modifier has an id, the same potion drunk twice replaces itself and only renews the time. Call `apply` for every stat again in `CharacterAdded`, and `Stats.clear` in `PlayerRemoving`.

## Stacking rules

Decide per effect and write it into its definition:

| Rule | Example | How |
| --- | --- | --- |
| Refresh | speed potion | same id, new expiry |
| Stack with a cap | poison, up to 5 | one modifier with a `stacks` number |
| Strongest wins | two slows | on adding, keep the larger one per kind |
| Independent | boosts from different sources | different ids |

Order of maths: all additions first, then all multiplications. Say so in tooltips ("+20 %" of what?). Multipliers that multiply each other grow fast; additive percent that is summed first is easier to balance.

## Effects over time

- Poison, burn and regeneration are entries in one list: target, amount per tick, interval, next tick time, end time, source.
- One loop on the server works through the list. Damage goes through the game's single damage function, so armour, kill credit and safe zones apply.
- Ticks of 0.5 or 1 second are enough and show nice numbers.

## Control effects

If the game has stun, root, slow or silence, they decide whether fights feel fair.

- Keep stuns short (0.5 to 1.5 s). After a stun give a short immunity or let each further stun last half as long.
- Slows have a floor, for example never below 40 % speed.
- A stun is a flag the ability and movement code checks on the server (`Stats.value(player, "Stunned") > 0`), plus a movement change. It is not `Anchored = true` on the character, which breaks physics and replication.
- Give players an answer: a cleanse, a block, or a visible warning before the effect lands.

## Show it

- Each effect has an icon, a colour (good or bad) and a remaining time. A row of icons near the health bar, built from attributes or one replicated list.
- On the character: a small looping particle or tint per effect, played by the clients.
- Paid or event boosts ("2x coins for 15 minutes") are the same system with long durations. Save their remaining time in the player's data so that leaving does not eat them, and decide whether the clock runs offline.

## Test

Two of the same effect, opposite effects together, effect ends while dead, player leaves while affected, effect applied by a player who left, and a thousand effects for server time.

## Sources

- Roblox Creator Docs: [Humanoid](https://create.roblox.com/docs/reference/engine/classes/Humanoid),
  [Properties and attributes](https://create.roblox.com/docs/scripting/attributes),
  [Schedule code](https://create.roblox.com/docs/scripting/scheduler)
