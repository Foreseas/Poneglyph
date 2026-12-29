---
name: build-roblox-camera-cutscenes
description: "use this when building skippable client-side camera cutscenes and scripted camera shots in Roblox with Luau — setting Workspace.CurrentCamera.CameraType to Scriptable, animating CFrame and FieldOfView with TweenService, cancelling safely, and handing back to the default camera with Enum.CameraType.Custom and CameraSubject (Kamera, Cutscene, Zwischensequenz, TweenService, Roblox). Not for server-side physics or default character controls."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator-docs (commit 83b1fed, 2026-12-24; live docs checked 2026-12-25): workspace/camera, classes/Camera.yaml, classes/TweenService.yaml, enums/CameraType.yaml. 2026-12-29: Camera (CameraType Scriptable, CameraSubject), TweenBase (Completed also fires on Cancel with PlaybackState), workspace/camera (update Focus every frame when Scriptable) and RunService BindToRenderStep in creator-docs commit c8bbcdb."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp"
  resources: "references/background.md"
  tags: "roblox, luau, camera, cutscenes, tweenservice, client, ui"
  example-task: "Play a two-shot intro cutscene on the Roblox client with TweenService, support a Skip button that cancels immediately, and restore the player's default camera cleanly."
---
# Build Roblox camera cutscenes

## When to use / not
- Use for client-side intro pans, boss reveals, dialogue shots, or scripted flythrough sequences driven by `Workspace.CurrentCamera`, `Enum.CameraType.Scriptable`, and `TweenService`.
- Not for server-side game-state changes, awarding cutscene rewards without server checks, or replacing gameplay physics.
- Never manipulate `CurrentCamera` from a Server `Script` — camera rendering and control belong strictly on the client.
- Not for games with their own custom camera system; there, hand control back through that system instead of forcing the default camera.

## Steps
1. **Run cutscenes on the client with a cancellation token:** manage playback in a client `ModuleScript` (called by a `LocalScript`). Keep a monotonically increasing `activeToken` and reference to the active `Tween` so a Skip action or second cutscene overrides cleanly.
2. **Capture prior state and switch to Scriptable:** save the initial `camera.FieldOfView`, then set `camera.CameraType = Enum.CameraType.Scriptable` so Roblox's default camera scripts stop overwriting `camera.CFrame`. While scriptable, update `camera.Focus` every frame, for example with `RunService:BindToRenderStep` under a name only this sequence uses.
3. **Play shots via `TweenService:Create`:** interpolate `CFrame` (and optional `FieldOfView`) with `TweenInfo.new(duration, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)`. `tween.Completed:Wait()` also returns when the tween is cancelled, so continue only if the token still matches and the returned state is `Enum.PlaybackState.Completed`.
4. **Keep the player's character safe:** if needed during gameplay cutscenes, temporarily disable movement/UI prompts locally while keeping the server authoritative (do not grant invulnerability based solely on a client flag).
5. **Tear down in one fixed order on every exit** (end, skip, error, respawn, camera swap): first invalidate the token; then cancel only this sequence's `Tween`, unbind only its render step, and disconnect only its listeners; then reset `FieldOfView`, set `CameraSubject` to the current character's `Humanoid`, and return to the default camera with `Enum.CameraType.Custom`. Keep this teardown internal so no caller can restore while shots keep running.
6. **Tie `CharacterAdded` and camera replacement to the active sequence:** while it plays, listen to `Player.CharacterAdded`, the current `Humanoid.Died`, and `Workspace:GetPropertyChangedSignal("CurrentCamera")`, and end the sequence on any of them.

## Pitfalls
- Forgetting to set `Enum.CameraType.Scriptable` first, causing the default camera script to fight the tween every frame.
- Leaving `CameraType` stuck on `Scriptable` when a Skip button is clicked, a shot errors, or the player dies/respawns.
- Waiting on `tween.Completed:Wait()` without checking a cancellation token and the playback state, causing overlapping shots to run after Skip.

Background, code example and sources: [references/background.md](references/background.md).
