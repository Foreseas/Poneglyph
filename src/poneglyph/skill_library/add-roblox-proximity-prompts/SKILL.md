---
name: add-roblox-proximity-prompts
description: "use this when adding interaction prompts to doors, switches, buttons or items in a Roblox game with ProximityPrompt, choosing ActionText, ObjectText, keyboard and gamepad keys, MaxActivationDistance, RequiresLineOfSight, Exclusivity, HoldDuration or ClickablePrompt, handling Triggered on the server, managing all prompts through ProximityPromptService, or building a custom prompt UI (ProximityPrompt, Interaktionstaste, Taste E gedrückt halten, Nähe-Prompt, HoldDuration, ProximityPromptService)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): ui/proximity-prompts (parent to BasePart, Model or Attachment; ObjectText, ActionText, KeyboardKeyCode, GamepadKeyCode; MaxActivationDistance, RequiresLineOfSight default true, Exclusivity OnePerButton/OneGlobally/AlwaysShow, AlwaysShow caution that prompts with the same keycode all trigger; HoldDuration 0 triggers immediately; ClickablePrompt, mobile can always tap; service events and which are LocalScript only), reference/engine/classes/ProximityPrompt (works parented to BasePart, Attachment, or Model with PrimaryPart set; defaults ActionText Interact, KeyboardKeyCode E, GamepadKeyCode ButtonX; MaxIndicatorDistance default 0 disables indicator; Style Custom with PromptShown/PromptHidden in a LocalScript; Triggered, TriggerEnded), reference/engine/classes/ProximityPromptService (Enabled, MaxIndicatorsVisible default 16 clamped [0, 64], MaxPromptsVisible, PromptTriggered). 2026-12-29: client-server boundary guidance applied. Example no longer disables the prompt for everyone and re-checks character, health and distance on the server before reserving the reward. Example moved to references/background.md."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze"
  resources: "references/background.md"
  tags: "roblox, proximityprompt, proximitypromptservice, interaction, holdduration, input"
  example-task: "Add a hold-to-open prompt to a door that grants a reward on the server only once per player."
---
# Add Roblox proximity prompts

## When to use / not
- Use when players should interact with objects in the 3D world, such as doors, light switches, buttons or pickups, by pressing or holding a key, a gamepad button or tapping.
- Use when several prompts overlap, a prompt should require holding, or all prompts should be handled in one script.
- Not for securing prompt handlers against exploiters; distance and spam checks on the server are a separate security topic.
- Not for custom on-screen buttons that are not tied to a world object.
- Never trust a prompt trigger alone for rewards or purchases; check the game conditions on the server before granting anything.
- Never rely on `Enabled = false` set on the client to stop other clients or the server logic.

## Steps
1. **Insert the prompt:** parent a `ProximityPrompt` to the `BasePart`, `Attachment` or `Model` the player interacts with. A model needs its `PrimaryPart` set.
2. **Label it:** `ObjectText` is an optional object name, `ActionText` the action (default `Interact`). `KeyboardKeyCode` defaults to `E`, `GamepadKeyCode` to `ButtonX`. The prompt shows the right input for keyboard, gamepad and touch.
3. **Control visibility:** `MaxActivationDistance` sets the range in which the prompt appears. `RequiresLineOfSight` (default true) hides it when the path from the camera to the object is obstructed; the parent part or model is excluded from this check.
4. **Choose exclusivity:** `OnePerButton` shows only one prompt per input keycode; `OneGlobally` shows only one prompt at a time regardless of keycode; `AlwaysShow` keeps all in-range prompts visible. With `AlwaysShow`, all visible prompts using the same keycode trigger on that key, so use it with care.
5. **Choose interaction:** `HoldDuration` is the seconds the key must be held; `0` triggers immediately. `ClickablePrompt` allows clicking the prompt UI; on phones and tablets players can always tap the prompt regardless of this property.
6. **Handle triggers:** connect `Triggered` on the prompt, or `ProximityPromptService.PromptTriggered` to handle all prompts in one place. Both pass the player. `TriggerEnded` fires when the key is released, for actions that last while held.
7. **Use the service:** `ProximityPromptService.Enabled = false` hides all prompts, for example during parts of a round. `MaxPromptsVisible` limits how many prompts are shown.
8. **Optional indicators:** `MaxIndicatorDistance` above `0` shows a lightweight indicator while the player is farther than `MaxActivationDistance` but within that distance; default `0` disables it. `MaxIndicatorsVisible` defaults to 16 and is clamped to [0, 64].
9. **Custom UI:** set `Style` to `Custom` so no default UI is provided, then create and remove your UI in `PromptShown` and `PromptHidden` in a `LocalScript`. `PromptShown` and `PromptHidden` fire client-side only.

## Pitfalls
- Parenting a prompt to a model without a `PrimaryPart`.
- Using `AlwaysShow` with several prompts on the same key, so one key press triggers all of them.
- Connecting `PromptShown` in a server script and expecting it to fire.
- Granting rewards in `Triggered` without server-side checks of state, ownership or cooldowns.

A server example that keeps the prompt enabled for other players and re-checks the player and distance is in [references/background.md](references/background.md).

Background and sources: [references/background.md](references/background.md).
