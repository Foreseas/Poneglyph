# Build Roblox camera cutscenes: background

## Notes
Roblox's default camera scripts update `Workspace.CurrentCamera` continuously for every `Enum.CameraType` **except** `Enum.CameraType.Scriptable`. While `Scriptable` is active, client code can tween `Camera.CFrame` and `Camera.FieldOfView` with `TweenService` or drive per-frame paths via `RunService:BindToRenderStep`. The camera guide recommends updating `Camera.Focus` every frame in `Scriptable` mode. The example restores the default camera (`CameraSubject` = local `Humanoid`, `CameraType.Custom`); a custom camera system needs its own hand-back.

## Luau example (client skippable cutscene controller)
```luau
--!strict
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

export type CameraShot = {
	cframe: CFrame,
	duration: number,
	fov: number?,
}

local RunService = game:GetService("RunService")
local FOCUS_BIND = "CutsceneFocus"

type Session = {
	camera: Camera,
	fov: number,
	tween: Tween?,
	conns: { RBXScriptConnection },
}

local active: Session? = nil
local activeToken = 0

-- Single internal exit: a session that is no longer 'active' counts as cancelled.
local function stopSession()
	local session = active
	if not session then
		return
	end
	activeToken += 1
	active = nil
	if session.tween then
		session.tween:Cancel()
		session.tween = nil
	end
	RunService:UnbindFromRenderStep(FOCUS_BIND)
	for _, conn in session.conns do
		conn:Disconnect()
	end
	table.clear(session.conns)

	local camera = Workspace.CurrentCamera
	if camera then
		local character = Players.LocalPlayer.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			camera.CameraSubject = humanoid
		end
		camera.FieldOfView = session.fov
		camera.CameraType = Enum.CameraType.Custom
	end
end

local function playCutscene(shots: { CameraShot })
	local camera = Workspace.CurrentCamera
	if not camera or #shots == 0 then
		return
	end
	stopSession()
	local myToken = activeToken
	local session: Session = { camera = camera, fov = camera.FieldOfView, tween = nil, conns = {} }
	active = session

	local function stopIfMine()
		if activeToken == myToken then
			stopSession()
		end
	end

	local ok, err = pcall(function()
		camera.CameraType = Enum.CameraType.Scriptable
		RunService:BindToRenderStep(FOCUS_BIND, Enum.RenderPriority.Camera.Value + 1, function()
			camera.Focus = camera.CFrame * CFrame.new(0, 0, -20)
		end)
		local player = Players.LocalPlayer
		table.insert(session.conns, player.CharacterAdded:Connect(stopIfMine))
		table.insert(session.conns, Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(stopIfMine))
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			table.insert(session.conns, humanoid.Died:Connect(stopIfMine))
		end
		for _, shot in shots do
			if activeToken ~= myToken then
				return
			end
			local goal: { [string]: any } = { CFrame = shot.cframe }
			if shot.fov then
				goal.FieldOfView = shot.fov
			end
			local info = TweenInfo.new(shot.duration, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
			local tween = TweenService:Create(camera, info, goal)
			session.tween = tween
			tween:Play()
			local state = tween.Completed:Wait()
			if activeToken ~= myToken or state ~= Enum.PlaybackState.Completed then
				return
			end
			session.tween = nil
		end
	end)
	if not ok then
		warn("Cutscene error:", err)
	end
	stopIfMine()
end

return {
	playCutscene = playCutscene,
	cancelCutscene = stopSession,
}
```

## Result format
Client `CutsceneController` module exposing only `playCutscene(shots)` and `cancelCutscene()`, with token-guarded tweens and hand-back to the default camera. The 20-stud focus offset is only an example; choose a point in or near the area being shown.

## Failure cases
- `Workspace.CurrentCamera` is temporarily `nil` on early client startup: guard against `nil` before reading or writing camera properties.
- Shot target part is streamed out (with `StreamingEnabled`): pass resolved `CFrame` values or preload/wait safely before starting the cutscene.
- Player triggers Skip while `tween.Completed:Wait()` is suspended: the token is invalidated first, `tween:Cancel()` fires `Completed`, and the waiting loop exits without starting another shot.

## Sources
- Roblox Creator Docs — Customize the camera: https://create.roblox.com/docs/workspace/camera
- Roblox Creator Docs — TweenService API Reference: https://create.roblox.com/docs/reference/engine/classes/TweenService
- Roblox Creator Docs — Camera API Reference: https://create.roblox.com/docs/reference/engine/classes/Camera
- Roblox Creator Docs — TweenBase API Reference: https://create.roblox.com/docs/reference/engine/classes/TweenBase
- Roblox Creator Docs — RunService API Reference: https://create.roblox.com/docs/reference/engine/classes/RunService
