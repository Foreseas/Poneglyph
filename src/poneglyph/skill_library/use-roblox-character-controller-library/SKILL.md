---
name: use-roblox-character-controller-library
description: "use this when enabling or extending the Roblox Character Controller Library (CCL) beta for character movement: Avatar Settings, Classic Movement versus High-Fidelity Motion, standard abilities such as Running, Jumping and Climbing, and custom abilities with labels, StartsWhen, RunsWhile, TimedLabels and lifecycle callbacks (Character Controller Library, Charaktersteuerung, AvatarAbilities, Movement, Dash, Ability)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: characters/character-controller-library and its custom-abilities page (creator-docs c8bbcdb); CCL is documented as beta."
  not-checked: "code was not run in Roblox Studio; beta APIs can change; only Luau syntax was checked, since @rbx/AvatarAbilities and AbilityDefinition cannot be resolved outside Roblox"
  resources: "references/background.md"
  tags: "roblox, character-controller-library, avatarabilities, movement, abilities, luau"
  example-task: "Enable the Roblox Character Controller Library and model the duration and cooldown of an ability with TimedLabels."
---
# Use the Roblox Character Controller Library

## When to use / not
- Use when character movement should be built from modular abilities instead of the fixed Humanoid state machine.
- Not for projects that must avoid beta features; CCL is currently in beta.
- Never disable Getting Up while Falling Down stays enabled; characters could fall down and never get up.
- Never register two abilities with the same Name; that throws an error.

## Steps
1. **Enable the beta:** File > Beta Features > AvatarAbilities Character Controller Library.
2. **Choose the motion system:** open Avatar Settings from the Avatar tab, select Movement, and choose Classic Movement, which is CCL with the look and feel of the legacy Humanoid system. High-Fidelity Motion is a separate opt-in beta motion system.
3. **Review abilities:** Running, Jumping, Climbing and the other standard abilities are enabled by default. Disabling Running prevents characters from moving along the ground.
4. **Define an ability:** an ability is an `AbilityDefinition` table in a shared `ModuleScript` (for example in `ReplicatedStorage`) with a unique `Name`, optional `Labels` and `TimedLabels`, `StartsWhen` and `RunsWhile` conditions, conflict fields `Blocks`, `Stops`, `Suspends` and `ExclusiveGroup`, optional `Input`, and callbacks `OnSetup`, `OnStart`, `OnStop`, `OnUpdate` and `OnTeardown`.
5. **Coordinate with labels:** an active ability broadcasts its labels, and conditions test them. `TimedLabels.OnStart` and `TimedLabels.OnStop` broadcast labels for a duration; require the absence of a cooldown label in `StartsWhen` (`Not("DashCooldown")`). `TimedLabels.Consumes` removes labels when the ability activates.
6. **Add input without repeating it:** set `Input` with an `InputName`, `Mode = "Press"` for a one-shot action, and an `ActionSlot`. CCL adds the input trigger to `StartsWhen` itself; referencing the input in `StartsWhen` or `RunsWhile` throws an error, so use `RunsWhile` for world conditions only.
7. **Apply movement in a callback:** for a dash, apply an impulse to `managerCtx.AbilityOwner.PrimaryPart` in `OnStart`, along `managerCtx.RootLookVector`, scaled by mass. Use `OnUpdate` for continuous forces.
8. **Write callbacks for simulation:** they run in both client prediction and the server simulation. Keep them deterministic, do not yield, and keep state that must survive rollback in `abilityCtx.State`. Keep one-time effects such as rewards or purchases out of replayable simulation callbacks and handle them in ordinary server code.
9. **Register on the server:** for each character, get the manager with `AvatarAbilities.waitForAbilityManager(character, timeout)` and call `manager:AddAbility(moduleScript)`.
10. **Test the cooldown:** confirm the ability moves the character on input, cannot start again during the cooldown, and works again afterwards. `AbilityManager:HasLabel("DashCooldown")` shows whether the label is present.

## Pitfalls
- Treating CCL as a released feature.
- Putting the input itself into `StartsWhen` or `RunsWhile`.
- Copying the example below and expecting a working dash; it has no input, movement or registration.
- Reusing a Name for similar abilities instead of giving each a different Name and a shared label.

### TimedLabels example only
This fragment, adapted from the Roblox guide, shows timing and cooldown labels for a module. It needs the Roblox runtime; `@rbx/AvatarAbilities` and `AbilityDefinition` are unavailable to a standalone Luau type checker.


```luau
--!strict
-- ModuleScript: timing and cooldown labels only.
local AvatarAbilities = require("@rbx/AvatarAbilities")
local Identifiers = AvatarAbilities.Identifiers
local Rule = AvatarAbilities.Rule
local Sensor = Identifiers.Sensor
local All, Not = Rule.All, Rule.Not

local Dash: AvatarAbilities.AbilityDefinition = {
	Name = "Dash",
	StartsWhen = All(Sensor.Ground, Not("DashCooldown")),
	RunsWhile = "Dashing",
	TimedLabels = {
		OnStart = { Dashing = 1 },
		OnStop = { DashCooldown = 2 },
	},
}

return Dash
```

Background and sources: [references/background.md](references/background.md).
