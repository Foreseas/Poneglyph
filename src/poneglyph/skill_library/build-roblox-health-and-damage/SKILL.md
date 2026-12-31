---
name: build-roblox-health-and-damage
description: "Build health, damage, death and respawn in Roblox: one damage function on the server, armour and damage types, spawn protection, teams and friendly fire, kill credit and assists, regeneration, health bars and damage numbers, spawn locations and what happens on death. Use for combat rules, teams, respawn problems and kills that are counted wrong."
metadata:
  version: "1.0.0"
  tags: "roblox-health-damage, roblox, takedamage, respawn, teams, kill-credit, spawnlocation, friendly-fire"
  requires: "code-reading, code-editing"
  example-task: "Add teams with no friendly fire, kill credit and three seconds of spawn protection to my Roblox game."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox health and damage

Every weapon, trap, poison and fall in the game should call the same server function. Rules such as teams, armour, safe zones and kill credit then exist once.

The rules inside the sample (no self damage, no friendly fire, an armour formula, kill credit) are examples of rules. Keep the ones this game has, leave out the rest, and take numbers from the request or the game's existing weapons.

## One damage function

```lua
-- Server module
local Players = game:GetService("Players")

local Damage = {}

local CREDIT_TIME = 10 -- seconds a hit counts for kill credit, an example value
local lastHit: { [Humanoid]: { attacker: Player, time: number } } = {}

export type Info = { amount: number, attacker: Player?, kind: string? }

function Damage.apply(target: Humanoid, info: Info): number
	if target.Health <= 0 then
		return 0
	end
	local character = target.Parent
	if not character or character:FindFirstChildOfClass("ForceField") then
		return 0
	end
	local victim = Players:GetPlayerFromCharacter(character)
	local attacker = info.attacker
	if attacker and victim then
		if attacker == victim then
			return 0 -- example rule: no self damage
		end
		if attacker.Team and attacker.Team == victim.Team and not attacker.Neutral then
			return 0 -- example rule: no friendly fire
		end
	end
	-- example rule: armour with falling returns
	local armour = character:GetAttribute("Armour") or 0
	local amount = info.amount * 100 / (100 + armour)
	amount = math.min(amount, target.Health)
	target.Health -= amount
	if attacker then
		lastHit[target] = { attacker = attacker, time = os.clock() }
	end
	return amount
end

function Damage.killer(target: Humanoid): Player?
	local hit = lastHit[target]
	lastHit[target] = nil
	if hit and os.clock() - hit.time <= CREDIT_TIME then
		return hit.attacker
	end
	return nil
end

return Damage
```

- The function returns what was really dealt; use that for damage numbers and statistics.
- `100 / (100 + armour)` never reaches zero damage and each point is worth a little less than the one before. Percent reductions that add up reach 100 % and make players immortal.
- `Humanoid:TakeDamage()` already respects a `ForceField`; setting `Health` directly does not, which is why the function checks for it.
- NPCs use the same function. For a kill by an NPC or the world, `attacker` is nil.

## Death and credit

Connect `Humanoid.Died` once per character on the server. There: ask `Damage.killer`, give the kill, write the kill feed, drop loot, start the respawn. The window `CREDIT_TIME` gives the kill to the last attacker when the victim falls off a cliff. For assists keep a short list of attackers with time and damage instead of only the last one.

Clean up `lastHit` when the humanoid is destroyed, or key it by character and clear it in `CharacterRemoving`.

## Respawn

- `Players.RespawnTime` sets the delay. For rounds or revives set `Players.CharacterAutoLoads = false` and call `player:LoadCharacterAsync()` when your rules say so.
- Spawn protection: a `SpawnLocation` with `Duration` greater than 0 gives a `ForceField` for that many seconds. For your own spawns create a `ForceField` in the character with `Visible` on or off and remove it after the time or on the first attack by the protected player.
- Choose spawns away from enemies and out of sight lines. Spawning into a fight twice in a row makes players leave.
- Decide what death costs and say it: nothing, a share of carried loot, time. The harsher the loss, the fairer the fight must feel.

## Teams

Only for games with teams.

- `Team` objects in the `Teams` service; `player.Team` assigns. `SpawnLocation.TeamColor` with `Neutral = false` ties a spawn to a team. Turn `AllowTeamChangeOnTouch` off unless you want it.
- Balance when assigning: put the new player into the smaller team, and keep parties together.
- Show the team everywhere: name colour, outline on team mates, colour of the health bar.

## Health and regeneration

- `Humanoid.MaxHealth` and `Health`. Raise `MaxHealth` first, then `Health`.
- Default characters regenerate slowly through a script named `Health` in the character. Put your own Script named `Health` into `StarterCharacterScripts` to replace it, for example with "no healing for 5 seconds after damage, then fast".
- Healing goes through one function too, so that anti-heal effects and statistics work.

## Show it

Pick what fits the game and its existing interface.

- Default health bars above heads: `Humanoid.HealthDisplayType` and `HealthDisplayDistance`. For your own, hide the default (`DisplayDistanceType = None`) and use a `BillboardGui`.
- The own health bar belongs on the screen; flash it and tint the screen edge on damage.
- Damage numbers are made on the attacker's client from the returned amount: pop, drift up, fade. Bigger and another colour for critical hits.
- The victim needs to know where damage came from: a direction marker for a moment.

## Do not trust

Clients send "I attacked", never "I dealt 50 damage to X". The server works out amount and target and checks range, cooldown and line of sight before it calls `Damage.apply`.

## Sources

- Roblox Creator Docs: [Humanoid](https://create.roblox.com/docs/reference/engine/classes/Humanoid) (Health, TakeDamage),
  [Implement teams](https://create.roblox.com/docs/players/teams),
  [SpawnLocation](https://create.roblox.com/docs/reference/engine/classes/SpawnLocation),
  [Character name/health display](https://create.roblox.com/docs/characters/name-health-display),
  [Players](https://create.roblox.com/docs/reference/engine/classes/Players) (RespawnTime, CharacterAutoLoads)
