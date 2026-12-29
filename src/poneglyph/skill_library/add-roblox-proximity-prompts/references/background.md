# Add Roblox proximity prompts — Background

## Defaults
| Property | Default |
| --- | --- |
| ActionText | Interact |
| KeyboardKeyCode | E |
| GamepadKeyCode | ButtonX |
| RequiresLineOfSight | true |
| MaxIndicatorDistance | 0 (indicator disabled) |

## Exclusivity
- OnePerButton: only one prompt visible per input keycode; prompts with different keycodes are all visible.
- OneGlobally: only one prompt visible at any time, regardless of proximity or keycode; the camera's view direction decides.
- AlwaysShow: prompts are always visible when in range, assuming nothing else prevents it; all visible prompts with the same keycode trigger on that key.

## Events
| Event | Notes |
| --- | --- |
| Triggered / PromptTriggered | key pressed, or hold completed when HoldDuration is non-zero |
| TriggerEnded / PromptTriggerEnded | key released |
| PromptButtonHoldBegan / PromptButtonHoldEnded | only for non-zero HoldDuration; useful for hold progress UI |
| PromptShown / PromptHidden | client-side, LocalScripts; PromptShown passes the input type |
| IndicatorShown / IndicatorHidden | client-side; only when MaxIndicatorDistance > 0 |

Service events pass the prompt as the first argument.

## Custom prompt buttons
`ProximityPrompt:InputHoldBegin()` and `InputHoldEnd()` let a custom prompt GUI button signal the start and end of a press.

## Server checks
The prompt decides when the UI appears, but a client can still fire triggers in ways the UI would not allow. Keep rewards, purchases and state changes on the server and re-check conditions there. The example disables the prompt on the server after the first reward and remembers rewarded players until they leave.

## Server example

```luau
--!strict
-- Script in ServerScriptService: hold-to-open door prompt, one reward per player.
local prompt = workspace:WaitForChild("Door"):WaitForChild("ProximityPrompt") :: ProximityPrompt
prompt.ActionText = "Open"
prompt.HoldDuration = 1

local rewarded: { [Player]: boolean } = {}

local function promptPosition(): Vector3?
	local parent = prompt.Parent
	if parent and parent:IsA("Attachment") then
		return parent.WorldPosition
	elseif parent and parent:IsA("BasePart") then
		return parent.Position
	elseif parent and parent:IsA("Model") then
		return parent:GetPivot().Position
	end
	return nil
end

prompt.Triggered:Connect(function(player: Player)
	if rewarded[player] then
		return
	end
	-- The client triggers this event, so re-check the player and the distance on the server.
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local where = promptPosition()
	if not root or not humanoid or humanoid.Health <= 0 or not where then
		return
	end
	if (root.Position - where).Magnitude > prompt.MaxActivationDistance + 4 then
		return
	end
	rewarded[player] = true -- reserve before granting, with no yield in between
	-- Keep the prompt enabled so other players can still use it.
	-- Grant the reward here on the server.
end)

game:GetService("Players").PlayerRemoving:Connect(function(player: Player)
	rewarded[player] = nil
end)
```

## Sources
- https://create.roblox.com/docs/ui/proximity-prompts
- https://create.roblox.com/docs/reference/engine/classes/ProximityPrompt
- https://create.roblox.com/docs/reference/engine/classes/ProximityPromptService
