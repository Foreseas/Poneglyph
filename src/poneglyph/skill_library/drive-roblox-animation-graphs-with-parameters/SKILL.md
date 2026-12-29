---
name: drive-roblox-animation-graphs-with-parameters
description: "use this when Roblox animation clips should be blended or layered in the Animation Graph Editor and driven at runtime with AnimationTrack:SetParameter, or when you need to know which side (client or server) must set graph parameters under Workspace.AuthorityMode Automatic or Server (Animation Graph, Blend Tree, SetParameter, Animationen mischen)."
metadata:
  version: "1.0.0"
  status: "partial"
  basis: "2026-12-29: animation/graph-editor (building a graph, API integration, limits, replication) and the AnimationTrack reference (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally; graph asset ID and parameter name are examples"
  resources: "references/background.md"
  tags: "roblox, animation-graph, blend-tree, animator, animation"
  example-task: "Build a Roblox animation graph and drive its speed parameter from the character's horizontal movement."
---
# Drive Roblox animation graphs with parameters

## When to use / not
- Use when clips should be blended or layered with node logic instead of manual scripting.
- Use when graph parameters should follow gameplay values, or when other players do not see parameter changes.
- Not for authoring the keyframes of a single clip (see `create-roblox-custom-character-animations`).
- Not for procedural reaching or looking (see `aim-roblox-limbs-with-ikcontrol`).
- Never base server-side gameplay decisions on graph parameters that a client sets.

## Steps
1. **Create the graph:** open **Graph Editor** in the **Avatar** tab, select the rig, and choose **Graph ⟩ New**.
2. **Connect nodes:** insert Clip nodes with animation IDs and combine them, for example an Add node with Base and Additive ports. Connect the result to the graph output's **Pose** port and preview with the play button.
3. **Expose parameters:** drag a node input such as Speed into empty space to create a parameter. Name it and note the name for your scripts. Stay at or below the soft limit of 16 parameters per graph.
4. **Publish and load:** publish the graph, put its asset ID in an `Animation`, load it with `Animator:LoadAnimation` and play the track.
5. **Pick the side that sets parameters** (the mode is fixed by `Workspace.AuthorityMode` when the Animate script is created):
   - NPC, any mode: server.
   - Player character, `Automatic`: the owning client; values replicate to the server and other clients.
   - Player character, `Server`: both server and owning client. **Graph ⟩ Create Animate script** generates this setup.
6. **Set values:** call `SetParameter(name, value)`. `AssemblyLinearVelocity.Magnitude`, as in the guide's sample, includes vertical motion; for horizontal speed, drop the Y component first. `GetParameterDefaults()` lists available parameters.
7. **Limit traffic in Server mode:** prefer numbers or booleans over strings and reuse existing parameters through Luau expressions.

## Pitfalls
- Calling `SetParameter` only on the client for a player character in `Server` mode.
- Using 3D speed for locomotion, so falling or jumping counts as running.
- Passing NaN or infinity; such values become 0 and produce a warning.

```luau
--!strict
-- LocalScript for the owning client with Workspace.AuthorityMode = Automatic.
local RunService = game:GetService("RunService")
local character = script.Parent :: Model
local animator = character:WaitForChild("Humanoid"):WaitForChild("Animator") :: Animator
local root = character:WaitForChild("HumanoidRootPart") :: BasePart

local animation = Instance.new("Animation")
animation.AnimationId = "rbxassetid://000000000" -- replace with your published graph ID
local track = animator:LoadAnimation(animation)
track:Play()

local conn = RunService.PreSimulation:Connect(function()
	local v = root.AssemblyLinearVelocity
	track:SetParameter("humanoidSpeed", Vector3.new(v.X, 0, v.Z).Magnitude)
end)
character.Destroying:Once(function()
	conn:Disconnect()
end)
```

Background and sources: [references/background.md](references/background.md).
