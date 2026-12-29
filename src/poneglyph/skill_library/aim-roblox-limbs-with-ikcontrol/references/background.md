# Aim Roblox limbs with IKControl — Background

Requirement: parent the control to a `Humanoid` or `AnimationController` that has an `Animator`.

## IKControl properties
| Property | Meaning |
| --- | --- |
| Type | How the solver satisfies the control: Transform, Position, Rotation, LookAt |
| EndEffector | Point that reaches the target: BasePart, Bone, Motor6D or Attachment (the short summary in the reference lists only BasePart and Bone) |
| Target | Object with a world position: BasePart, Attachment, Bone or Motor6D |
| ChainRoot | Far end of the chain, for example the upper arm. The reference calls it an ancestor of EndEffector; in its own R15 example the chain follows the joints between sibling parts |
| Weight | Influence over the underlying animation, in [0, 1] |
| Pole | Optional instance that sets which way the chain bends |
| SmoothTime | Average seconds to smoothly reach the target |
| Priority | Solve order; higher values have higher priority |
| Enabled | On by default |

## Sources
- https://create.roblox.com/docs/animation/inverse-kinematics
- https://create.roblox.com/docs/reference/engine/classes/IKControl
