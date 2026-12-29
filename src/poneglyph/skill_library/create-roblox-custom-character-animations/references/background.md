# Create Roblox custom character animations — Background

## Interface
- Media / playback controls: animation name, playback options, position indicator in seconds:frames.
- Track list: rig name, Manage IK window, menu for additional tracks, menu with Add Keyframe and Delete Track.
- Timeline: scrubber, time/frame units, menu with Timeline Unit, Frame Rate and Animation Events toggle.

## Easing
| Style | Behavior |
| --- | --- |
| Linear | constant speed |
| Constant | no interpolation; snaps to the next keyframe |
| CubicV2 | cubic ease in or out |
| Elastic | like attached to a rubber band |
| Bounce | bouncy start or end |

| Direction | Behavior |
| --- | --- |
| In | slower at the beginning, faster toward the end (default) |
| Out | faster at the beginning, slower toward the end |
| InOut | In at the beginning, Out from halfway |

## Local animation data
Saving keeps progress as a `KeyframeSequence` in `ServerStorage`. Games should normally reference a published animation. If local data is needed, reference the `ObjectValue` in the rig's `AnimSaves` folder rather than `ServerStorage` directly. Since `ServerStorage` does not replicate, move `KeyframeSequence` or `CurveAnimation` objects to `ReplicatedStorage` if clients need them.

## Playing the published animation
The snippet loads the published asset with `Animator:LoadAnimation`. Replace `rbxassetid://0` with the asset ID copied from the Toolbox. It runs as a LocalScript on the local character.Default character animations and catalog bundles play at Core priority.

## Sources
- https://create.roblox.com/docs/animation/editor
- https://create.roblox.com/docs/reference/engine/enums/AnimationPriority
