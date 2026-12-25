---
name: handle-roblox-input-across-devices
description: "Make a Roblox game playable on phone, keyboard and mouse, and gamepad: actions with the Input Action System, touch buttons, key hints that change with the device, menus with gamepad focus, rebinding and testing. Use for controls, mobile support and console support."
metadata:
  version: "1.0.0"
  tags: "roblox-input, roblox, mobile-controls, gamepad, touch-buttons, keybinds, input-action-system"
  requires: "code-reading, code-editing"
  example-task: "Make my Roblox game playable with phone, keyboard and controller."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Handle Roblox input across devices

Most players use a phone. Plan the controls for two thumbs and then add keyboard and gamepad, not the other way round.

## Plan actions, not keys

| Action | Keyboard | Gamepad | Touch |
| --- | --- | --- | --- |
| Attack | left mouse button | R2 | large button on the right |
| Sprint | Shift | L3 | full stick or button |
| Interact | E | X | prompt itself |
| Menu | Tab | Y | icon at the top |

At most four permanent touch buttons. More needs a wheel, context buttons or automation. On phones, tapping small things in the world is imprecise, so offer buttons or a `ProximityPrompt`, which supports all devices by itself.

## Input Action System

The current way is to describe input as instances: `InputContext` (a situation) contains `InputAction` (attack), which contains one `InputBinding` per device.

- `InputContext`: `Enabled`, `Priority`, `Sink`. One for playing, one for menus, one for vehicles. When a menu opens, enable its context with higher priority and `Sink`, and the game no longer receives these keys.
- `InputAction.Type`: `Bool` for buttons, `Direction1D` for triggers, `Direction2D` for sticks and movement.
- `InputBinding`: `KeyCode`, or `Up/Down/Left/Right` for four keys, or `UIButton` for a touch button.

```lua
-- LocalScript; the instances are in ReplicatedStorage.Inputs.PlayContext
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local playContext = ReplicatedStorage:WaitForChild("Inputs"):WaitForChild("PlayContext")
local attack: InputAction = playContext:WaitForChild("Attack")

attack.Pressed:Connect(function()
	Combat.requestAttack() -- your module; the server still checks everything
end)
```

`Pressed` and `Released` belong to `Bool`, `StateChanged` works for all types. Existing projects with `ContextActionService` or `UserInputService` keep working; do not mix two systems for the same action. When you use `UserInputService.InputBegan`, ignore events with
`gameProcessedEvent == true`, or typing in the chat triggers attacks.

## Which device now?

Use `UserInputService.PreferredInput` (`Touch`, `KeyboardAndMouse`, `Gamepad`) and react to changes. Do **not** use `TouchEnabled` as a test for phones, because laptops with touch screens have it too.

```lua
local UserInputService = game:GetService("UserInputService")

local function refresh()
	local input = UserInputService.PreferredInput
	touchControls.Visible = input == Enum.PreferredInput.Touch
	hints:Show(input) -- "E", "X" or nothing
end

UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refresh)
refresh()
```

For hints, `InputAction.PreferredBinding` gives the matching binding. Never write "Press E" as fixed text.

## Touch

- Leave out the areas of the thumbstick (bottom left) and the jump button (bottom right). Put your own buttons in a curve round the jump button.
- At least 44 points large, with space between, and clear feedback when pressed.
- Holding and dragging must work together with moving. Check with two fingers at the same time.
- Respect notches and rounded corners through `ScreenInsets`.
- Aiming: larger targets, aim help, automatic fire as an option.

## Gamepad

- When a window opens, set `GuiService.SelectedObject` to the first sensible button, and clear it when it closes. B always goes back.
- Every button must be reachable with the stick. Check the order in lists and grids.
- Use analogue values, for example light pushing for slow walking, and a small dead zone.
- Vibration is short, only for the player concerned, and can be switched off.

## Settings

Sensitivity separately for mouse, stick and touch, invert vertical axis, hold or toggle for sprint and aiming, left-handed layout. Save them in the profile.

## Test

Studio: Device Simulator for screen sizes and touch, Controller Emulator for gamepads. Then a real phone, because thumbs, heat and delay do not appear in a simulator. Check: change the device while playing, open the chat during a fight, rotate the
phone, play the whole first session with each kind of input.

## Sources

- Roblox Creator Docs: [Input overview](https://create.roblox.com/docs/input),
  [Input Action System](https://create.roblox.com/docs/input/input-action-system), [Mobile input](https://create.roblox.com/docs/input/mobile),
  [Device Simulator](https://create.roblox.com/docs/studio/device-simulator), [Controller Emulator](https://create.roblox.com/docs/studio/controller-emulator)
