---
name: build-roblox-melee-combat
description: "Build Roblox melee and ability combat: startup, active and recovery phases, combos, hitboxes, block and parry, stun and knockback, cooldowns, abilities as data and server checks that remain fair with delay. Use for sword fighting, anime battle, boxing and boss fights with close combat."
metadata:
  version: "1.0.0"
  tags: "roblox-melee, roblox, combat, combos, hitbox, block, parry, fighting"
  requires: "code-reading, code-editing"
  example-task: "Build sword combat for my Roblox game with combos, block, parry, stun and good hitboxes."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox melee combat

Good close combat is a conversation: the attack announces itself, hits, and leaves an opening. Without these three phases only clicking speed counts.

## An attack is data

```lua
export type Attack = {
	animationId: string,
	startup: number, -- visible announcement
	active: number, -- hitbox is on
	recovery: number, -- opening for the opponent
	damage: number,
	stun: number,
	knockback: number,
	size: Vector3,
}
```

| | startup | active | recovery |
| --- | --- | --- | --- |
| light hit | 0.15 to 0.25 s | 0.1 s | 0.2 s |
| heavy hit | 0.4 to 0.6 s | 0.15 s | 0.5 s |
| boss attack | 0.7 to 1.2 s | 0.3 s | 1 s and more |

These are starting points. Under 0.15 seconds nobody can react; with network delay you must add about 0.1.

A combo is a list of attacks and a time window for the next button. The last hit throws the opponent back and has a long recovery, so that a combo ends. Store a press shortly before the end of recovery and carry it out afterwards; this
makes the controls feel reliable.

## State in one place

Each fighter has exactly one state on the server: `Idle, Attacking, Blocking, Stunned, Dodging, Dead`, with an end time. All rules read it: may I attack, block, dodge? Do not spread it over ten boolean values, because this is how "attack during stun"
bugs arise. Compare `os.clock()` with the end time instead of starting timers that cancel each other.

## Hits

1. Client plays the animation at once and reports "light attack".
2. Server checks state, cooldown and weapon, then starts its own timetable.
3. During `active` it searches several times with `workspace:GetPartBoundsInBox(cframe, size, overlapParams)` in front of the attacker. A list ensures that each target is hit once per attack.
4. Check for each hit: alive, enemy, not protected, within reach, no wall between.

`Touched` on a swinging sword is unreliable: it depends on frame rate and animation, and the client can influence it. Make hitboxes a little larger than the weapon. Shift them forward by the attacker's speed × delay, otherwise runners never hit.
Show hitboxes in a test mode; most problems are visible at once.

If the attacker's client reports hits for a better feeling, the server must check distance, angle, time window and state with a small reserve, as with a shot.

## Defence

- **Block:** reduces damage, costs endurance, does not help from behind. When endurance is gone, the guard breaks.
- **Parry:** the first 0.15 to 0.25 seconds of a block. Reward: attacker is stunned. Failure: longer recovery, otherwise everyone just taps.
- **Dodge:** short invulnerability, direction chosen by the player, cooldown.
- **Protection against endless stun:** each further stun in a row is shorter, or after some hits the victim is free for a second.

## Knockback

A character's physics belong to its player. An impulse from the server therefore often does nothing or jerks. Tell the victim's client to apply it, for example `root:ApplyImpulse(direction * root.AssemblyMass * speed)`, and check on the server that the
character really moved. For computer opponents the server applies it.

## Feel

Very short stop of both animations (0.05 to 0.1 seconds) on a hit, flash, sound by strength, small camera push only for the two involved, lines following the blade with `Trail`. The opponent must turn or stagger. The announcement needs its own
sound; for bosses also a mark on the ground.

## Abilities

Each one is an entry with cooldown, cost, phases and effect. The server owns the cooldowns and sends the end time, the client only shows it. Every strong ability needs an answer: seen early, dodged, blocked or used up.

## Test

With 150 ms delay: simultaneous hits, parry at the last moment, dying during your own attack, weapon change in a combo, three against one, against a wall. Then let two people fight ten times: does the better one win, and does the loser know why?

## Sources

- Roblox Creator Docs: [Animation events](https://create.roblox.com/docs/animation/events),
  [Collisions](https://create.roblox.com/docs/workspace/collisions), [Assemblies](https://create.roblox.com/docs/physics/assemblies),
  [Network ownership](https://create.roblox.com/docs/scripting/security/network-ownership)
- Server decides about hits, weapons as data: [SurvivorCore](https://github.com/TemujinCalidius/SurvivorCore) (MIT)
