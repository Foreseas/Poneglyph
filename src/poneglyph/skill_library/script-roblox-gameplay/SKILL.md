---
name: script-roblox-gameplay
description: Implement Roblox gameplay systems such as character controllers, abilities, combat hit validation, checkpoints, rounds, inventories, and economy rules with server authority and responsive local feedback. Use when building or debugging Roblox gameplay mechanics, character behavior, or match flow.
metadata:
  version: "1.0.0"
  tags: "roblox-gameplay, gameplay, character, combat, humanoid, rounds, inventory"
  requires: "code-reading, code-editing"
  example-task: "Implement a server-authoritative dash ability with a cooldown and client feedback in a Roblox game."
  resources: "references/gameplay-patterns.md, references/sources.md"
---

# Script Roblox gameplay

Gameplay code coordinates three views of the same event: what the player sees and
feels immediately, what the server decides happened, and what is ultimately saved or
broadcast. Keep those separate. The client may predict presentation; the server
validates and applies the outcome.

## Treat the character as a lifecycle

A player's character is replaced on every respawn. Do not capture it once at join.
Handle `CharacterAdded`, wait for the `Humanoid` and `HumanoidRootPart`, apply the
player's current stats, and connect character-scoped events. Disconnect those
connections on `CharacterRemoving`. Check that the character and humanoid are alive
before acting on a signal from the previous life.

For movement stats, compute the final `WalkSpeed`, `JumpPower`/`JumpHeight`, and any
status modifiers on the server from authoritative data, then apply them. If using
`JumpHeight`, set `Humanoid.UseJumpPower = false`. For a respawn or teleport, use
`Model:PivotTo` where appropriate and zero the root's linear and angular velocity so
the old motion does not carry over.

## Abilities and combat

Implement an action as a small pipeline:

1. The client sends intent and minimal data (ability ID, aim direction/point, sequence
   number), and may immediately play a local animation, sound, or camera effect.
2. The server resolves the attacker from the first callback argument and checks
   alive state, action state, cooldown, resource cost, and input values.
3. For a hit, the server evaluates range and line of sight against static geometry,
   with a latency tolerance, and applies damage/effect once.
4. The server replicates the compact result; clients play the confirming effects and
   correct any wrong prediction.

Do not let the client name the victim's `Humanoid`, the damage amount, or the
cooldown. Use server-side definitions for damage and cooldown. For a request ID,
ignore a duplicate already processed. Remember `math.isfinite` for numbers; `NaN`
breaks ordinary comparisons.

## Rounds, turns, and checkpoints

Give a round or match one server-owned state machine with explicit states (for
example `waiting`, `starting`, `active`, `ending`) and one place that transitions
between them. Participant membership, current turn, scores, and timers belong on the
server. A client countdown is only a display.

Stamp timers with a generation/token so a delayed task from an earlier turn or
round cannot change the current one. When a player leaves mid-round, remove them or
advance the turn immediately. Do not wait for a disconnected participant's input.
Validate that a received action belongs to the player whose turn it is. The Imperium
round model is a useful reference for participant/turn structure, though its polling
loops deserve simplification in new code.

For an obstacle course, keep checkpoints and unlocks server-owned and ordered. A
checkpoint advances the player only if it is the expected next one in the current
world. Save progress at meaningful points and on leave. Moving platforms and hazards
can be animated locally from `workspace:GetServerTimeNow()` so every client sees the
same phase; the server still decides kills, finishes, and rewards.

## Inventory and economy

Validate all trades and purchases on the server against server-side definitions.
Represent quantities as positive integers with explicit caps; reject negative,
fractional, or non-finite values. Apply a multi-part trade atomically: validate both
sides first, then commit both changes. Use server-side `Random.new()` for rewards and
keep drop rates in an auditable weight table, not hidden in presentation code.

Keep `leaderstats`/attributes for display and simple replication, but read and write
the canonical store. If a receipt or trade can be retried, make the operation
idempotent by purchase/request ID.

## Verify

Test respawn during an ability, death during a combo, disconnect during a round,
duplicate inputs, rapid inputs, `NaN`/wrong-type payloads, and two players acting on
the same target. Check that no extra damage, reward, or item is granted. Watch
performance: avoid per-frame loops over every player, unbounded `Touched` handlers,
and recreating models/animation objects each time. Verify on a real low-end device
when Humanoids, particles, or many NPCs are involved.

Read [gameplay patterns](references/gameplay-patterns.md) for APIs, validation
checks, a round skeleton, and economy/checkpoint recipes. Read
[sources](references/sources.md) for the documentation and game examples.
