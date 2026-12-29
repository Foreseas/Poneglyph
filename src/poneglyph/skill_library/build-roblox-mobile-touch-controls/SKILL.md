---
name: build-roblox-mobile-touch-controls
description: "use this when adding or fixing on-screen touch buttons, mobile controls, or cross-platform actions in a Roblox game (Handy-Steuerung, Touch-Buttons, mobile Steuerung, Bildschirm-Buttons) with the Input Action System (InputContext, InputAction, InputBinding.UIButton), legacy ContextActionService touch buttons, thumb zones and safe areas (ScreenInsets)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Input Action System page (contexts, UIButton touch binding, Pressed/Released, StateChanged fires once, GetState polling), ContextActionService reference (BindAction not recommended and planned for deprecation, max 7 touch buttons, client-only, Cancel state), Position and size page (reserved zones, thumb zones, jump-button example), Screen insets include (CoreUISafeInsets default, None only for non-interactive UI), Mobile input page (PreferredInput, ScreenOrientation) were opened and the API names, limits and statements above compared with them 2026-12-29: scripting/security/network-ownership (WalkSpeed can be changed locally, movement validation), InputBinding.UIButton and InputContext.Enabled in creator-docs commit c8bbcdb."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally; speeds, stamina and intervals are example values; gamepad and VR input not covered"
  resources: "references/background.md"
  tags: "roblox, mobile, touch-controls, input-action-system, contextactionservice, ui, safe-area"
  example-task: "Add a Roblox sprint button for phones that also works with Shift and gamepad Y, placed near the default jump button and clear of notches."
---
# Build Roblox mobile touch controls

## When to use / not
- Adding custom actions (sprint, attack, interact) that phone and tablet players trigger with on-screen buttons, or migrating ContextActionService bindings to the Input Action System.
- Not for pure UI navigation without gameplay actions.
- Not for detecting speed hacks; changing `WalkSpeed` on the server does not stop a modified client, so competitive games also need server-side movement validation.

## Steps
1. Prefer the Input Action System for new work: the ContextActionService reference says `BindAction` and related binding methods are not recommended for new work and are planned for deprecation; `BindActionToInputTypes` is already deprecated.
2. Create a `Folder` named `Inputs` in `ReplicatedStorage`, put an `InputContext` (e.g. `PlayContext`) in it, and add one `InputAction` per action. Default `InputAction.Type` is `Enum.InputActionType.Bool`, which fits buttons.
3. Add child `InputBinding`s: keyboard (`KeyCode = Enum.KeyCode.LeftShift`), gamepad (`Enum.KeyCode.ButtonY`), and touch by setting the binding's `UIButton` to your on-screen `GuiButton`. At runtime, point `UIButton` at the copy of the button that is shown in the player's `PlayerGui`, and set it again whenever that UI is rebuilt (for example after respawn).
4. Handle input in a client script (Script with `RunContext = Enum.RunContext.Client`, or a LocalScript): connect `InputAction.Pressed` and `InputAction.Released`. For held analog input, `StateChanged` fires once per change, so poll `GetState()` each frame instead.
4. Handle input in a client script (Script with `RunContext = Enum.RunContext.Client`, or a LocalScript): connect `InputAction.Pressed` and `InputAction.Released`. For gameplay such as sprinting, send only the intent (wants to sprint or not). The server checks the character's state and stamina, decides the allowed speed, and recomputes it together with other movement effects. For held analog input, `StateChanged` fires once per change, so poll `GetState()` each frame instead.
6. Place buttons in thumb reach: the docs advise against frequently used buttons outside easy-to-reach zones and recommend positioning custom buttons relative to default controls such as the jump button. Thumb zones differ between phones and tablets (a button 40% below the top edge is reachable on a phone but almost unreachable on a tablet). Keep the bottom-left and bottom-right reserved zones of the default controls clear. Reset held intents such as sprint when the context changes and when the character respawns.
7. Keep interactive UI inside safe areas: leave `ScreenGui.ScreenInsets` at the default `Enum.ScreenInsets.CoreUISafeInsets`; `None` can hide UI behind notches or the top bar and is only for non-interactive content such as backgrounds.
8. Show or hide touch-only buttons by input type, changing `Visible` on the button currently in `PlayerGui`: `UserInputService.PreferredInput` reflects the primary input and changes when a gamepad or keyboard is connected; `TouchEnabled` only says a touchscreen exists.
9. If you maintain legacy code: `ContextActionService` works only in client LocalScripts, `BindAction(name, handler, createTouchButton, ...)` creates at most 7 touch buttons, `GetButton` yields and returns nil when no button exists, and handlers receive `Enum.UserInputState.Cancel` when an in-progress action is overridden or unbound.
10. Test on simulated phones and tablets with Device Simulator and on a real device; the docs note buttons that look fine on a monitor can be too small on a 5-inch screen.

## Pitfalls
- Trusting the client: a sprint or attack button only sends a request; speed, cooldowns and damage must be decided on the server. Even then, clients can alter `WalkSpeed` locally, so validate actual movement where it matters.
- Using `StateChanged` for held analog input and expecting repeated events; it fires once per change.
- Placing buttons in the top area for tablets or inside the reserved bottom corners of the default thumbstick and jump button.
- Setting `ScreenInsets = Enum.ScreenInsets.None` on a ScreenGui with buttons, so notches or the top bar cover them.
- Starting new projects on `ContextActionService:BindAction`, which is planned for deprecation.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
