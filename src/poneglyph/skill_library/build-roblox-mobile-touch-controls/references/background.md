# Build Roblox mobile touch controls: background

## Notes
Legacy ContextActionService pattern, for maintenance only: `ContextActionService:BindAction("Sprint", handler, true, Enum.KeyCode.LeftShift, Enum.KeyCode.ButtonY)`; the third argument creates the touch button, which you can move with `SetPosition`, retitle with `SetTitle` or fetch with `GetButton` (yields). Bindings stack: the most recently bound action for an input runs first, and returning `Enum.ContextActionResult.Pass` forwards the input to the next one.

The Input Action System docs recommend one top-level context even if you use only one. `InputActionLabel` (beta) can display the current binding per device without code; `InputAction.PreferredBinding` gives the binding that best matches the current device for custom hint UI.

Orientation: games run in landscape by default (`StarterGui.ScreenOrientation`); `PlayerGui.ScreenOrientation` changes it at runtime.

## Client example (not run in Roblox Studio)
```lua
--!strict
-- Script in ReplicatedStorage.Inputs.PlayContext.Sprint, RunContext = Client
-- TouchBinding has no fixed UIButton. Button: StarterGui.TouchControls.SprintButton
-- RemoteEvent: ReplicatedStorage.SprintRequest
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local sprint = script.Parent :: InputAction
local context = sprint.Parent :: InputContext
local touchBinding = sprint:WaitForChild("TouchBinding") :: InputBinding
local request = ReplicatedStorage:WaitForChild("SprintRequest") :: RemoteEvent
local player = Players.LocalPlayer

local wanted = false
local lastSent = false

local function setWanted(value: boolean)
	wanted = value
end
sprint.Pressed:Connect(function()
	setWanted(true)
end)
sprint.Released:Connect(function()
	setWanted(false)
end)
context:GetPropertyChangedSignal("Enabled"):Connect(function()
	if not context.Enabled then
		setWanted(false)
	end
end)
player.CharacterAdded:Connect(function()
	setWanted(false)
end)

-- coalesce rapid taps; the latest intent is always delivered
task.spawn(function()
	while true do
		if wanted ~= lastSent then
			lastSent = wanted
			request:FireServer(wanted)
		end
		task.wait(0.1)
	end
end)

local current: GuiButton? = nil
local function refreshButton()
	if current then
		current.Visible = UserInputService.PreferredInput == Enum.PreferredInput.Touch
	end
end
local function attach(child: Instance)
	if child.Name ~= "TouchControls" then
		return
	end
	local button = child:WaitForChild("SprintButton", 5)
	if button and button:IsA("GuiButton") and child.Parent then
		current = button
		touchBinding.UIButton = button
		refreshButton()
	end
end
local playerGui = player:WaitForChild("PlayerGui")
playerGui.ChildAdded:Connect(attach)
local existing = playerGui:FindFirstChild("TouchControls")
if existing then
	task.spawn(attach, existing)
end
UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refreshButton)
```

## Server example (not run in Roblox Studio)
Other effects (slows, boosts) should set `SpeedMultiplier` on the character instead of writing `WalkSpeed` directly. All numbers are example values.

```lua
--!strict
local Players = game:GetService("Players")
local request = game:GetService("ReplicatedStorage"):WaitForChild("SprintRequest") :: RemoteEvent

local WALK, SPRINT, STEP = 16, 26, 0.1
type State = { want: boolean, stamina: number }
local states: { [Player]: State } = {}

request.OnServerEvent:Connect(function(player, want)
	local s = states[player]
	if s and typeof(want) == "boolean" then
		s.want = want -- stored only; applied at a fixed rate below
	end
end)

local function track(player: Player)
	states[player] = { want = false, stamina = 100 }
	player.CharacterAdded:Connect(function()
		states[player] = { want = false, stamina = 100 }
	end)
end
for _, p in Players:GetPlayers() do
	track(p)
end
Players.PlayerAdded:Connect(track)
Players.PlayerRemoving:Connect(function(player)
	states[player] = nil
end)

while true do
	local dt = task.wait(STEP)
	for player, s in states do
		local character = player.Character
		local h = character and character:FindFirstChildOfClass("Humanoid")
		if character and h then
			local canSprint = h.Health > 0 and not h.Sit and character:GetAttribute("Stunned") ~= true
			local sprinting = s.want and canSprint and s.stamina > 0
			s.stamina = math.clamp(s.stamina + (if sprinting then -20 else 10) * dt, 0, 100)
			if s.stamina == 0 then
				s.want = false
			end
			local mult = character:GetAttribute("SpeedMultiplier")
			local factor = if typeof(mult) == "number" then mult else 1
			local speed = (if sprinting then SPRINT else WALK) * factor
			if h.WalkSpeed ~= speed then
				h.WalkSpeed = speed
			end
		end
	end
end
```

## Result format
List of actions with their keyboard, gamepad and touch bindings; the context layout (folder, contexts, priorities); button placement relative to the jump button; ScreenInsets setting per ScreenGui; test matrix (phone, tablet, desktop, gamepad) with pass/fail.

## Failure cases
- Touch button does nothing: the `InputBinding.UIButton` reference is empty or points to a GuiButton in a ScreenGui that is disabled.
- Action fires on desktop but not on phone: no touch binding with `UIButton`, or the button is covered by another GuiObject with higher ZIndex.
- Sprint stays on after respawn: reset the intent on `CharacterAdded` and when the context is disabled, on both sides.
- Repeated presses reach the server in bursts: the server only stores the latest intent and applies it at a fixed rate, so a release is not dropped by a naive rate limit.
- More than 7 legacy ContextActionService touch buttons: extra buttons are not created.

## Sources
- Roblox Creator Docs, Input Action System: https://create.roblox.com/docs/input/input-action-system
- Roblox Creator Docs, Mobile input: https://create.roblox.com/docs/input/mobile
- Roblox Engine API, ContextActionService: https://create.roblox.com/docs/reference/engine/classes/ContextActionService
- Roblox Engine API, InputBinding: https://create.roblox.com/docs/reference/engine/classes/InputBinding
- Roblox Creator Docs, Position and size UI objects (reserved zones, thumb zones): https://create.roblox.com/docs/ui/position-and-size
- Roblox Creator Docs, On-screen UI containers (screen insets): https://create.roblox.com/docs/ui/on-screen-containers
- Roblox Creator Docs, Test on hardware (touch targets): https://create.roblox.com/docs/performance-optimization/test-on-hardware
- Roblox Creator Docs, Network ownership, movement validation, and physics: https://create.roblox.com/docs/scripting/security/network-ownership
