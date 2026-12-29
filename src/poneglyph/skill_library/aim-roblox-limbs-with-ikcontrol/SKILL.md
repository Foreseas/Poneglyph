---
name: aim-roblox-limbs-with-ikcontrol
description: "use this when a Roblox character should reach for, look at or stand on something procedurally with IKControl (Type, EndEffector, Target, ChainRoot, Pole, Weight, SmoothTime), or when elbows or knees bend unnaturally under IK (IKControl, Inverse Kinematik, Hand greift, Fuß auf Stufe)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: animation/inverse-kinematics and the IKControl reference (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally; whether a control created on the client is visible to others was not checked"
  resources: "references/background.md"
  tags: "roblox, ikcontrol, inverse-kinematics, animation, animator"
  example-task: "Make a Roblox R15 character's left hand reach for a door handle with IKControl."
---
# Aim Roblox limbs with IKControl

## When to use / not
- Use when a rig should reach, point or plant a limb on a target without authoring a clip for every position.
- Not for authoring the keyframes of a single clip (see `create-roblox-custom-character-animations`).
- Not for blending clips in an animation graph (see `drive-roblox-animation-graphs-with-parameters`).
- Never assume an IK setup looks natural without testing it; a wrong setup can produce bad poses.

## Steps
1. **Check prerequisites and parent:** an `IKControl` must be a child of a `Humanoid` or `AnimationController` that has an `Animator`, and needs all four required properties, otherwise it has no effect. Before setup, confirm the rig has the expected parts (for example `RigType` R15) and the target exists; use timeouts when waiting for them.
2. **Set the required properties:** `Type` (`Position`, `Transform`, `Rotation` or `LookAt`), `EndEffector` (a `BasePart`, `Bone`, `Motor6D` or `Attachment`; an attachment selects which point on a part reaches the target), `Target` (for example a part or attachment) and `ChainRoot` (for example `LeftUpperArm` for the whole arm). The chain runs between the two through the rig's joints, so on an R15 rig they are siblings in the hierarchy; the reference calls this ancestor and descendant.
3. **Tune the motion:** `Weight` (0 to 1) sets how much the control affects the underlying animation, `Enabled` toggles it, `SmoothTime` is the average seconds to reach the target, `Pole` sets which way an elbow or knee bends, and `Priority` orders several controls.
4. **Constrain joints if they bend unnaturally:** a constraint works with the IKControl only if its attachments sit on the same parts as the `Motor6D` parts, the attachment positions match the `Motor6D` C0/C1 positions, and the constraint and control share the same parent model. The docs use a `HingeConstraint` for the elbow and a `BallSocketConstraint` with `LimitsEnabled` and `UpperAngle` 80 for the wrist.

## Pitfalls
- Leaving `Type`, `EndEffector`, `Target` or `ChainRoot` unset.
- Choosing a `ChainRoot` that is not connected to the end effector through the joint chain.
- Using the `IKControl.EndEffector` summary alone: it lists only `BasePart` and `Bone`, while the full description also allows `Motor6D` and `Attachment`.
- Constraint attachments that do not match the `Motor6D` attachments, so the constraint does not limit the joint.

```luau
--!strict
-- LocalScript: the local R15 character's left hand reaches for an attachment.
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")
local TIMEOUT = 5

local function child(parent: Instance?, name: string): Instance?
	return if parent then parent:WaitForChild(name, TIMEOUT) else nil
end

local function attachIK(character: Model)
	local humanoid = child(character, "Humanoid")
	if not humanoid or not humanoid:IsA("Humanoid") or humanoid.RigType ~= Enum.HumanoidRigType.R15 then
		warn("IK skipped: R15 Humanoid required")
		return
	end
	local animator = child(humanoid, "Animator")
	local hand = child(character, "LeftHand")
	local upperArm = child(character, "LeftUpperArm")
	local target = child(child(Workspace, "HandleTarget"), "Attachment")
	if not (animator and animator:IsA("Animator") and hand and hand:IsA("BasePart")
		and upperArm and upperArm:IsA("BasePart") and target and target:IsA("Attachment")) then
		warn("IK skipped: Animator, limb or target missing")
		return
	end
	if Players.LocalPlayer.Character ~= character then
		return
	end
	local ik = Instance.new("IKControl")
	ik.Type = Enum.IKControlType.Transform
	ik.EndEffector = hand
	ik.Target = target
	ik.ChainRoot = upperArm
	ik.Parent = humanoid
end

Players.LocalPlayer.CharacterAdded:Connect(attachIK)
if Players.LocalPlayer.Character then
	attachIK(Players.LocalPlayer.Character)
end
```

Background and sources: [references/background.md](references/background.md).
