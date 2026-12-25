---
name: animate-roblox-characters
description: "Create and play Roblox animations: rigs, priorities, Animator and AnimationTrack, markers for hits and steps, replacing default animations, tools, NPCs, inverse kinematics and why an animation does not play. Use for animation scripts, emotes, attack timing and rig problems."
metadata:
  version: "1.0.0"
  tags: "roblox-animation, roblox, animator, animation-tracks, rigs, emotes, ik"
  requires: "code-reading, code-editing"
  example-task: "My Roblox attack animation does not play for other players and the walking animation overrides it."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Animate Roblox characters

## Why does it not play?

Go through this list before rewriting anything:

1. **Owner:** the animation has to belong to the same person or group that owns the game. A foreign one fails with a message in the output.
2. **Rig:** an R6 animation does not work on R15 and vice versa.
3. **Priority:** `Core` is lower than `Idle`, then `Movement`, then `Action` (with `Action2` to `Action4`). An attack needs `Action`.
4. **Where it plays:** animations on the own character must be started by a LocalScript of this player; then all others see them. NPCs are animated by the server.
5. **Animator:** it must exist and have arrived. Use `WaitForChild("Animator")`; an `Animator` created on the client does not replicate.
6. **Anchored root, stopped track, weight 0,** or a track loaded again and again.

## Playing

```lua
-- LocalScript in StarterCharacterScripts
local character = script.Parent
local humanoid = character:WaitForChild("Humanoid")
local animator: Animator = humanoid:WaitForChild("Animator")

local animation = Instance.new("Animation")
animation.AnimationId = "rbxassetid://0" -- your own animation

local swing = animator:LoadAnimation(animation) -- load once, play often
swing.Priority = Enum.AnimationPriority.Action
swing.Looped = false

swing:GetMarkerReachedSignal("Hit"):Connect(function()
	-- sound, dust, trail: only show; damage is decided by the server with its own timetable
end)

local function playSwing(speed: number)
	swing:Play(0.05, 1, speed)
end
```

- `Animator:LoadAnimation`, not the old `Humanoid:LoadAnimation`.
- Load once for each character. Loading before each blow slows everything and reaches the limit of tracks.
- Preload important ones with `ContentProvider:PreloadAsync({ animation })`, or the first blow is invisible.
- Parts not mentioned in an animation keep their lower movement. An attack that moves only arms and upper body therefore works while running. Delete the keyframes of the legs.

## Good movement

- **Three parts:** wind-up (goes against the direction), action (very quick), follow-through (slow). The wind-up tells the opponent what is coming.
- Poses first, transitions later. If the silhouette is clear in black, the pose is good.
- 0.1 seconds of transition for attacks, 0.2 to 0.3 for calm movement.
- Hands, head and hair follow the body a little later.
- Loops: the first and the last keyframe are the same.
- Match walking speed and animation, otherwise the feet slide: change `track:AdjustSpeed()` with the real speed.

## Replacing standard movements

The `Animate` script of the character contains `StringValue`-like folders for idle, walk, run, jump, fall. Change the `AnimationId` there on the server in `CharacterAppearanceLoaded` or when the character appears. Copy the whole script only if you want to change the logic.

## NPCs and objects

- With humanoid: animate on the server through its `Animator`. With many NPCs only clients should play, controlled by an attribute.
- Without humanoid (chest, dragon, door): `AnimationController` with an `Animator` in it, parts connected by `Motor6D` or bones in a mesh.
- For simple turning and sliding, `TweenService` on the client is enough.

## Feet, hands, looking

`IKControl` puts hands on a steering wheel, lets heads follow something, and feet stand on steps. Set the type, end effector and target, and change `Weight` softly. Only for figures near the camera.

New avatars can use joints that react to physics (`StarterPlayer.AvatarJointUpgrade`). Code that searches for `Motor6D` in player characters may then find nothing; test both settings.

## Test

Two clients: does the other one see it? Attack while running, in the air, when changing the tool, right after respawning, with an avatar in unusual proportions, at 150 ms delay.

## Sources

- Roblox Creator Docs: [Use animations](https://create.roblox.com/docs/animation/using), [Animation events](https://create.roblox.com/docs/animation/events),
  [Animation Editor](https://create.roblox.com/docs/animation/editor), [Inverse kinematics](https://create.roblox.com/docs/animation/inverse-kinematics),
  [Animator](https://create.roblox.com/docs/reference/engine/classes/Animator)
