---
name: create-roblox-custom-character-animations
description: "use this when creating a custom character or rig animation in Roblox Studio with the Animation Editor, posing bones or meshes, editing keyframes and easing, looping, setting animation priority, reducing keyframes with Optimize Keyframes, saving to ServerStorage, or publishing the animation to Roblox and getting its asset ID, including renaming the final keyframe End for default animation replacements (Animation Editor, Animation erstellen, Animation hochladen, Keyframes, Easing, Loop, Priorität, Rig)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): animation/editor (open from Avatar tab or Window > Avatar, rigs only, Rig Generator, custom Motor6D rigs and AssemblyRootPart vs PrimaryPart, timeline seconds:frames at 30 frames per second, default 1 second duration, R toggles Move/Rotate, Spacebar plays, keyframe operations, easing styles Linear/Constant/CubicV2/Elastic/Bounce, easing directions In/Out/InOut, automatic and on-demand keyframe optimization, looping does not interpolate end to start, seven priorities, save as KeyframeSequence in ServerStorage, local data not replicated, export, rename final keyframe End case-sensitive for default animation replacement, group Creator field). 2026-12-29: per-joint priority and weight evaluation from enums/AnimationPriority compared with animation/editor (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; no animation was created or published; the Luau snippet was syntax and type checked locally with luau-compile and luau-lsp analyze"
  resources: "references/background.md"
  tags: "roblox, animation-editor, keyframes, easing, animation-priority, rig, publish-animation"
  example-task: "Create a looping wave animation for an R15 rig in the Roblox Animation Editor, publish it, and play it from a script."
---
# Create Roblox custom character animations

## When to use / not
- Use when authoring a new animation for a character or custom rig in Studio's Animation Editor and publishing it for use in games.
- Use when a looped animation jumps at the end, an animation is overridden by another, or a replacement for a default animation does not behave as expected.
- Not for playing, switching or debugging animations from scripts beyond loading the published asset.
- Not for inverse kinematics or procedural animation.
- Never reference the locally saved `KeyframeSequence` in `ServerStorage` as the game's animation source when a published animation is intended.
- Never publish a group game's animation under a personal creator if the group should own it.

## Steps
1. **Open the editor:** from Studio's **Avatar** tab or **Window** > **Avatar**. Animations can only be created with rigs. If there is no rig, insert a pre-built rig with the Rig Generator.
2. **Check custom rigs:** for a custom rig with `Motor6D` joints, check that `AssemblyRootPart` is the part that should stay stationary when joints animate. `PrimaryPart` does not set the assembly root.
3. **Select the rig** in the viewport or Explorer, then pose bones or meshes. Move the scrubber to the frame, then move or rotate the part; a track and keyframe appear. The timeline shows seconds:frames and animations run at 30 frames per second by default, so 0:15 is half a second. The timeline shows 1 second by default; enter a new value in the right-side box of the position indicator to extend it. `R` toggles Move and Rotate; `Spacebar` plays.
4. **Edit keyframes:** right-click to add a keyframe, which inserts at the time closest to the click, not at the scrubber. Drag to move, copy and paste to duplicate, Delete or Backspace to delete.
5. **Set easing:** styles are Linear (constant speed), Constant (snap, no interpolation), CubicV2, Elastic and Bounce. Directions are In, Out and InOut.
6. **Reduce keyframes:** Optimize Keyframes (⋯ menu in the playback controls) removes the least impactful keyframes with a slider; while the slider is used you can preview but not edit. Automatically, 3 or more consecutive keyframes with the same value lose the intermediary ones, and a track with only default values is removed.
7. **Loop and prioritize:** the Looping button loops the animation, but a loop does not interpolate between the final and first keyframes; duplicate the first keyframes as the final ones for a smooth loop. Priority from highest to lowest: Action4, Action3, Action2, Action, Movement, Idle, Core. The Animation Editor guide sums this up as a higher-priority animation overriding a lower one. The `AnimationPriority` reference is more precise: tracks are evaluated per joint from high to low priority until that joint's total weight reaches 1, so a lighter high-priority track leaves room for lower ones. Tracks of equal priority blend in proportion to their weights.
8. **Save:** Save or Save As stores a `KeyframeSequence` in `ServerStorage` and adds a reference in the rig's `AnimSaves` folder. Local data in `ServerStorage` does not replicate to clients.
9. **Export:** if the animation replaces a default character animation such as running or jumping, first rename the final keyframe `End` (case-sensitive) via Rename Keyframe. Then ⋯ > **Publish to Roblox**, enter title and description, choose the group in the **Creator** field if it is for a group-owned game, and submit. Copy the asset ID from the Toolbox.

## Pitfalls
- Expecting a looping animation to blend from its last pose back to its first.
- Adding a keyframe and finding it at the click position rather than the scrubber.
- Forgetting the `End` keyframe name when replacing default animations.
- Giving an idle animation a higher priority than movement or action animations.

```luau
--!strict
-- LocalScript: play a published animation on the local character.
local Players = game:GetService("Players")

local ANIMATION_ID = "rbxassetid://0" -- replace with the published asset ID

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid") :: Humanoid
local animator = humanoid:WaitForChild("Animator") :: Animator

local animation = Instance.new("Animation")
animation.AnimationId = ANIMATION_ID

local track = animator:LoadAnimation(animation)
track.Looped = true
track.Priority = Enum.AnimationPriority.Action -- example for an action; pick a level that fits
track:Play()
```

Background and sources: [references/background.md](references/background.md).
